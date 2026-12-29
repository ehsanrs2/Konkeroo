"""Resolve missing derived contextual inputs from pinned sources without replacing history."""

import argparse
import hashlib
import json
import os
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from english_exam.m4_affix_profile import affix_profile
from english_exam.m4_context_bank import bank as build_bank

VERSION = "context-dependency-registry-v1"

CONTENT_PIN = "5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a"
UNIT_PROFILE_PIN = "f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7"
LEXICAL_PIN = "7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50"
AFFIX_REVIEW_PIN = "40a8effc67a9765192b6d32310972e300f17d84ac5493fa6e245f034b085b0ba"
AFFIX_PROFILE_PIN = "df3dcc26e7180c094e70ff5bfcee431e20482c4622544a37d17619f8d8115f02"
CONTEXT_REVIEW_PIN = "888f3421df4c680f805fa106ccb698f17e3281bf9c7429c3956cb724256fa724"
BANK_PIN = "aa7855a83eee4021c99a31f1144603f81c242a7acb874808a56c011d90892808"
FOLLOWUP_PIN = "df3d051b3405acff097953ef315e07150ebf976736ba5d3e14607ee5bdb4c4f5"
TRANSFER_PIN = "b404e9f72254e418ecf5a1c3d9dd55b42f8cb1de370ddf625142ccd227142edb"
VALID_KINDS = frozenset(("immutable", "authored", "derived"))


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encoded(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


@dataclass(frozen=True)
class SourcePin:
    paths: tuple[str, ...]
    sha256: str
    kind: str = "immutable"


@dataclass(frozen=True)
class DerivedArtifact:
    name: str
    path: str
    sha256: str
    inputs: tuple[tuple[str, SourcePin], ...]
    build: Callable[[dict[str, tuple[Path, str]]], bytes] | None = None
    kind: str = "derived"


def _build_affix_profile(inputs: dict[str, tuple[Path, str]]) -> bytes:
    lexical_path, lexical_pin = inputs["lexical"]
    review_path, review_pin = inputs["affix_review"]
    source = json.loads(lexical_path.read_bytes())
    review = json.loads(review_path.read_bytes())
    return _encoded(affix_profile(source, review, lexical_pin, review_pin))


def _build_context_bank(inputs: dict[str, tuple[Path, str]]) -> bytes:
    result = build_bank(
        inputs["content"][0],
        inputs["content"][1],
        inputs["unit_profile"][0],
        inputs["unit_profile"][1],
        inputs["affix_profile"][0],
        inputs["affix_profile"][1],
        inputs["context_review"][0],
        inputs["context_review"][1],
    )
    return _encoded(result)


ARTIFACTS = (
    DerivedArtifact(
        "affix_profile",
        "morphology/konkeroo_affix_candidates_private_rebuild_r1.json",
        AFFIX_PROFILE_PIN,
        (
            (
                "lexical",
                SourcePin(
                    ("lexical/konkeroo_lexical_candidates_private_v1.json",),
                    LEXICAL_PIN,
                    "immutable",
                ),
            ),
            (
                "affix_review",
                SourcePin(
                    ("morphology/konkeroo_affix_review_private_rebuild_r1.json",),
                    AFFIX_REVIEW_PIN,
                    "authored",
                ),
            ),
        ),
        _build_affix_profile,
    ),
    DerivedArtifact(
        "context_bank",
        "contextual/konkeroo_context_lesson_bank_private_rebuild_r1.json",
        BANK_PIN,
        (
            (
                "content",
                SourcePin(
                    (
                        "konkeroo_m4_sense_reviewed.sqlite3",
                        "corpus/konkeroo_m4_sense_reviewed.sqlite3",
                    ),
                    CONTENT_PIN,
                    "immutable",
                ),
            ),
            (
                "unit_profile",
                SourcePin(
                    ("lexical/konkeroo_unit_lexical_candidates_private_v1.json",),
                    UNIT_PROFILE_PIN,
                    "derived",
                ),
            ),
            (
                "affix_profile",
                SourcePin(
                    ("morphology/konkeroo_affix_candidates_private_rebuild_r1.json",),
                    AFFIX_PROFILE_PIN,
                    "derived",
                ),
            ),
            (
                "context_review",
                SourcePin(
                    ("contextual/konkeroo_context_lesson_review_private_rebuild_r1.json",),
                    CONTEXT_REVIEW_PIN,
                    "authored",
                ),
            ),
        ),
        _build_context_bank,
    ),
    DerivedArtifact(
        "context_followup",
        "contextual/konkeroo_context_followup_private_rebuild_r1.json",
        FOLLOWUP_PIN,
        (
            (
                "bank",
                SourcePin(
                    ("contextual/konkeroo_context_lesson_bank_private_rebuild_r1.json",),
                    BANK_PIN,
                    "derived",
                ),
            ),
        ),
        None,
        "authored",
    ),
    DerivedArtifact(
        "context_transfer",
        "contextual/konkeroo_context_transfer_private_rebuild_r1.json",
        TRANSFER_PIN,
        (
            (
                "bank",
                SourcePin(
                    ("contextual/konkeroo_context_lesson_bank_private_rebuild_r1.json",),
                    BANK_PIN,
                    "derived",
                ),
            ),
        ),
        None,
        "authored",
    ),
)


def _validate_registry(artifacts: tuple[DerivedArtifact, ...]) -> None:
    names = set()
    paths = set()
    for artifact in artifacts:
        if artifact.name in names:
            raise ValueError(f"Duplicate artifact name: {artifact.name}")
        if artifact.path in paths:
            raise ValueError(f"Duplicate artifact path: {artifact.path}")
        if artifact.kind not in VALID_KINDS:
            raise ValueError(f"Invalid artifact kind: {artifact.kind}")
        if not artifact.path or Path(artifact.path).is_absolute():
            raise ValueError(f"Unsafe artifact path: {artifact.path}")
        if artifact.kind == "derived" and artifact.build is None:
            raise ValueError(f"Derived artifact has no builder: {artifact.name}")
        if artifact.kind != "derived" and artifact.build is not None:
            raise ValueError(f"Non-derived artifact has a builder: {artifact.name}")
        names.add(artifact.name)
        paths.add(artifact.path)
        for input_name, spec in artifact.inputs:
            if not input_name or spec.kind not in VALID_KINDS:
                raise ValueError(f"Invalid input declaration: {artifact.name}/{input_name}")
            if not spec.paths or any(not path or Path(path).is_absolute() for path in spec.paths):
                raise ValueError(f"Unsafe input path: {artifact.name}/{input_name}")
    _check_cycles(artifacts)


def _check_cycles(artifacts: tuple[DerivedArtifact, ...]) -> None:
    by_path = {artifact.path: artifact for artifact in artifacts}
    graph = {
        artifact.name: [
            by_path[relative].name
            for _, spec in artifact.inputs
            for relative in spec.paths
            if relative in by_path
        ]
        for artifact in artifacts
    }
    visiting: list[str] = []
    visited: set[str] = set()

    def visit(name: str) -> None:
        if name in visiting:
            cycle = visiting[visiting.index(name) :] + [name]
            raise ValueError(f"Dependency cycle: {' -> '.join(cycle)}")
        if name in visited:
            return
        visiting.append(name)
        for dependency in graph[name]:
            visit(dependency)
        visiting.pop()
        visited.add(name)

    for name in graph:
        visit(name)


def _source(
    root: Path, spec: SourcePin, available: dict[str, tuple[Path, str]] | None = None
) -> tuple[Path, str]:
    found = []
    for relative in spec.paths:
        path = root / relative
        if path.is_symlink():
            raise ValueError("Unsafe source pin")
        if path.exists():
            if not path.is_file():
                raise ValueError("Invalid source pin")
            data = path.read_bytes()
            found.append((path, _digest(data)))
    if not found and available:
        found = [available[relative] for relative in spec.paths if relative in available]
    if not found:
        raise ValueError("Missing source pin")
    digests = {digest for _, digest in found}
    if len(digests) != 1:
        raise ValueError("Conflicting source pins")
    digest = digests.pop()
    if digest != spec.sha256:
        raise ValueError("Source pin mismatch")
    return found[0][0], digest


def _stage(staging: Path, artifact: DerivedArtifact, payload: bytes) -> Path:
    path = staging / artifact.path
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(payload)
    return path


def write_versioned(base: Path, payload: bytes) -> tuple[Path, str]:
    """Write exact bytes exclusively, reusing identical revisions and preserving history."""
    for revision in range(1, 1000):
        path = base if revision == 1 else base.with_name(f"{base.stem}-r{revision}{base.suffix}")
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if not path.is_symlink() and path.is_file() and path.read_bytes() == payload:
                os.chmod(path, 0o600)
                return path, "reused"
            continue
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
        return path, "created"
    raise FileExistsError("No free versioned output filename")


def resolve(
    root: Path,
    output_dir: Path | None = None,
    *,
    artifacts: tuple[DerivedArtifact, ...] | None = None,
) -> dict:
    """Verify pinned inputs and reconstruct missing rebuildable artifacts transactionally."""
    root = Path(root)
    output_dir = root if output_dir is None else Path(output_dir)
    if root.is_symlink():
        raise ValueError("Unsafe private root")
    selected = ARTIFACTS if artifacts is None else artifacts
    _validate_registry(selected)
    outcomes: dict[str, dict] = {}
    available: dict[str, tuple[Path, str]] = {}
    pending: list[tuple[DerivedArtifact, bytes, str]] = []
    unresolved = list(selected)
    producers = {artifact.path for artifact in selected if artifact.build is not None}
    staging = Path(tempfile.mkdtemp(prefix=".context-dependencies-", dir=root))
    try:
        while unresolved:
            deferred: list[DerivedArtifact] = []
            progressed = False
            for artifact in unresolved:
                target = root / artifact.path
                if target.is_symlink():
                    raise ValueError("Unsafe historical artifact")
                inputs = {}
                wait_for_dependency = False
                for key, spec in artifact.inputs:
                    has_disk_source = any((root / relative).exists() for relative in spec.paths)
                    has_staged_source = any(relative in available for relative in spec.paths)
                    if (
                        not has_disk_source
                        and not has_staged_source
                        and any(relative in producers for relative in spec.paths)
                    ):
                        wait_for_dependency = True
                        break
                    path, digest = _source(root, spec, available)
                    inputs[key] = (path, digest)
                if wait_for_dependency:
                    deferred.append(artifact)
                    continue
                if target.exists():
                    if not target.is_file():
                        raise ValueError("Invalid historical artifact")
                    digest = _digest(target.read_bytes())
                    if digest != artifact.sha256:
                        raise ValueError("Historical artifact mismatch")
                    outcomes[artifact.name] = {
                        "name": artifact.name,
                        "path": artifact.path,
                        "sha256": digest,
                        "state": "PRESENT",
                    }
                    progressed = True
                    continue
                if artifact.build is None:
                    deferred.append(artifact)
                    continue
                payload = artifact.build(inputs)
                digest = _digest(payload)
                if digest != artifact.sha256:
                    raise ValueError("Reconstruction byte comparison failed")
                staged_path = _stage(staging, artifact, payload)
                available[artifact.path] = (staged_path, digest)
                pending.append((artifact, payload, digest))
                progressed = True
            if not progressed:
                if any(artifact.build is None for artifact in deferred):
                    raise ValueError("Missing authored contextual input")
                raise ValueError("Missing source pin")
            unresolved = deferred

        for artifact, payload, digest in pending:
            target = output_dir / artifact.path
            target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            path, state = write_versioned(target, payload)
            outcomes[artifact.name] = {
                "name": artifact.name,
                "path": artifact.path,
                "sha256": digest,
                "state": "RECONSTRUCTED" if state == "created" else "REUSED",
                "output": path.relative_to(output_dir).as_posix(),
            }
    finally:
        for path in sorted(staging.rglob("*"), reverse=True):
            if path.is_file():
                path.unlink()
            elif path.is_dir():
                path.rmdir()
        staging.rmdir()
    return {
        "version": VERSION,
        "status": "RESOLVED",
        "registry": {
            "artifact_count": len(selected),
            "kinds": {
                kind: sum(artifact.kind == kind for artifact in selected)
                for kind in sorted(VALID_KINDS)
            },
            "cycle_check": "passed",
        },
        "artifacts": [outcomes[artifact.name] for artifact in selected],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--output-dir", type=Path)
    args = parser.parse_args(argv)
    try:
        report = resolve(args.root, args.output_dir)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Context dependency resolution failed ({type(exc).__name__}).\n")
        return 1
    print(json.dumps(report, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
