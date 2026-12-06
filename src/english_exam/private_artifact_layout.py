"""Copy known private artifacts into a local layout without moving originals."""

import argparse
import hashlib
import json
import os
import re
import sys
import zipfile
from pathlib import Path

DIRECTORIES = (
    "corpus",
    "lexical",
    "morphology",
    "contextual",
    "rubrics",
    "evaluation",
    "v2-research",
    "manifests",
    "backups",
)
# None means observed digest only, never a documented pin.
ARTIFACTS = (
    (
        "corpus",
        "konkeroo_m4_sense_reviewed.sqlite3",
        "5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a",
    ),
    (
        "lexical",
        "konkeroo_lexical_candidates_private_v1.json",
        "7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50",
    ),
    (
        "lexical",
        "konkeroo_unit_lexical_candidates_private_v1.json",
        "f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7",
    ),
    (
        "morphology",
        "konkeroo_affix_review_private_v1.json",
        "88be1a14f04ced4c588b7a0071cc31d12711b89bf3c2951f1acd737c7e5ddda2",
    ),
    (
        "morphology",
        "konkeroo_affix_candidates_private_v1.json",
        "21c9111a167a8000cdd6b3016fba2f96450888a084e530c98eaa86b9c4709a80",
    ),
    (
        "contextual",
        "konkeroo_context_lesson_review_private_v1.json",
        "5798d598c8fbbf496bb4eeac7c5690bb3b6649934f9d02645a1ce5c863b3ec56",
    ),
    (
        "contextual",
        "konkeroo_context_lesson_bank_private_v1.json",
        "b7bcef69853e01bfcde4bcbb5d91d6afdc121d98de3993a9774f0e2a771b8e55",
    ),
    (
        "rubrics",
        "konkeroo_m4_rubrics_private_v1.json",
        "01659e4eee7649671420d94a6eeaad2e3386357eae2003791ae1c351a58a0a75",
    ),
    (
        "rubrics",
        "konkeroo_m4_rubrics_private_v2.json",
        "62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c",
    ),
    (
        "rubrics",
        "konkeroo_m4_rubrics_private_v3.json",
        "06ac9a59916bb797d9ed04f83db401c6a03ccb2c1c63e14a99f1b30232bb37cb",
    ),
    ("evaluation", "konkeroo_shadow_evaluation_v1.json", None),
    ("backups", "konkeroo_m3_handoff_private.zip", None),
    (
        "backups",
        "konkeroo_m4_sense_review_private.zip",
        "34e544134827a9d3283760069d44fbe19b7a4183d5ba938c87036b1521f56221",
    ),
    (
        "backups",
        "konkeroo_pedagogy_v2_handoff_private.zip",
        "4b78c27cb84d897dcfd7e533e4ce22abc95b29d855afd630feb8de2972f7cb6f",
    ),
    (
        "morphology",
        "konkeroo_affix_review_private_rebuild_r1.json",
        "40a8effc67a9765192b6d32310972e300f17d84ac5493fa6e245f034b085b0ba",
    ),
    (
        "morphology",
        "konkeroo_affix_candidates_private_rebuild_r1.json",
        "df3dcc26e7180c094e70ff5bfcee431e20482c4622544a37d17619f8d8115f02",
    ),
    (
        "contextual",
        "konkeroo_context_lesson_review_private_rebuild_r1.json",
        "888f3421df4c680f805fa106ccb698f17e3281bf9c7429c3956cb724256fa724",
    ),
    (
        "contextual",
        "konkeroo_context_lesson_bank_private_rebuild_r1.json",
        "aa7855a83eee4021c99a31f1144603f81c242a7acb874808a56c011d90892808",
    ),
    (
        "contextual",
        "konkeroo_context_followup_private_rebuild_r1.json",
        "df3d051b3405acff097953ef315e07150ebf976736ba5d3e14607ee5bdb4c4f5",
    ),
    (
        "contextual",
        "konkeroo_context_transfer_private_rebuild_r1.json",
        "b404e9f72254e418ecf5a1c3d9dd55b42f8cb1de370ddf625142ccd227142edb",
    ),
    (
        "manifests",
        "manifest-rebuild-r1.json",
        "9c772b34b954bed386902c7d3f2af8dd00893b31f90f2ef4ccb8a191c100a5e4",
    ),
    (
        "backups",
        "konkeroo_contextual_rebuild_r1_private.zip",
        "9b5b6f601c4d09aa53c834fff97d3657c585918ce839446e5aa5b3b02ccd3e97",
    ),
    (
        "contextual",
        "konkeroo_context_authoring_packet_private_expansion_r2.json",
        "5241439b0dc61149f37946ef407bfab3a8ddbdc4468c6e88a523c39a263f3863",
    ),
    (
        "contextual",
        "konkeroo_context_lesson_review_private_expansion_r2.json",
        "f4e73d1df86c5a2f298aefcc8cb2b21c54c04a3a2f60aa0f5521353a1fb5df3d",
    ),
    (
        "contextual",
        "konkeroo_context_lesson_bank_private_expansion_r2.json",
        "78d1d4571216b8575af9b2c4127915480b1c6762f100f1c45d035ab89681ae73",
    ),
    (
        "contextual",
        "konkeroo_context_followup_private_expansion_r2.json",
        "2bd642823d0155470ccc3ea1dd4e255109cc53535a256734ffd7dc339b8d1ee6",
    ),
    (
        "contextual",
        "konkeroo_context_transfer_private_expansion_r2.json",
        "8333a84f06da4cbf42027bb2074f61381fe7678077386d53f89182262b721d20",
    ),
    (
        "evaluation",
        "konkeroo_context_expansion_audit_private_r2.json",
        "cb5e08dfa389131d4e873548b8c476abbebe3d6a209b2b7fd0fb8d46ba141052",
    ),
    (
        "manifests",
        "manifest-expansion-r2.json",
        "7a142e8c16a9e61f79cf76780a3f758ef53fd1ec999d0498b9c5018851aa950d",
    ),
    (
        "backups",
        "konkeroo_contextual_expansion_r2_private.zip",
        "a2615180c9f8f53506afecd86fed372d105d3a214432fae18b02d0a39f6ba89a",
    ),
)


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _exclusive(path, data):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(data)


def _directory(path):
    if path.is_symlink() or (path.exists() and not path.is_dir()):
        raise ValueError("Unsafe layout directory")
    path.mkdir(mode=0o700, exist_ok=True)


def _sources(paths):
    found = {}
    for path in dict.fromkeys(paths):
        if path.is_symlink():
            raise ValueError("Symlink artifact is unsupported")
        if path.exists():
            if not path.is_file():
                raise ValueError("Artifact is not a regular file")
            found[path] = path.read_bytes()
    return found


def _entry(root, downloads, directory, name, pin, apply):
    target = root / directory / name
    found = _sources((target, root / name, downloads / name))
    result = {
        "path": f"{directory}/{name}",
        "expected_sha256": pin,
        "observed_sha256": None,
        "status": "MISSING",
    }
    if not found:
        return result
    digests = {_digest(data) for data in found.values()}
    if len(digests) != 1:
        result["status"] = "CONFLICT"
        return result
    digest = next(iter(digests))
    result["observed_sha256"] = digest
    if pin is not None and digest != pin:
        result["status"] = "PIN_MISMATCH"
        return result
    if target in found:
        result["status"] = "PRESENT"
    elif apply:
        _exclusive(target, next(iter(found.values())))
        if _digest(target.read_bytes()) != digest:
            raise ValueError("Copied artifact verification failed")
        result["status"] = "COPIED"
    else:
        result["status"] = "WOULD_COPY"
    return result


def _backup(root, path, manifest_path, entries):
    expected = {}
    fd = os.open(path, os.O_RDWR | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w+b") as stream:
        with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as archive:
            for entry in entries:
                if entry["status"] not in ("PRESENT", "COPIED"):
                    continue
                name = entry["path"]
                data = (root / name).read_bytes()
                if _digest(data) != entry["observed_sha256"]:
                    raise ValueError("Artifact changed before backup")
                archive.writestr(name, data)
                expected[name] = _digest(data)
            data = manifest_path.read_bytes()
            name = manifest_path.relative_to(root).as_posix()
            archive.writestr(name, data)
            expected[name] = _digest(data)
        stream.seek(0)
        with zipfile.ZipFile(stream) as archive:
            if archive.testzip() is not None or set(archive.namelist()) != set(expected):
                raise ValueError("Backup integrity failure")
            if any(_digest(archive.read(name)) != pin for name, pin in expected.items()):
                raise ValueError("Backup digest mismatch")


def organize(root, downloads, *, apply=False, label=None, backup=False):
    """Inventory only registered artifacts; never read learner or research databases."""
    if root.is_symlink() or downloads.is_symlink():
        raise ValueError("Use direct local directories")
    root, downloads = root.resolve(), downloads.resolve()
    if any((path / ".git").exists() for path in (root, *root.parents)):
        raise ValueError("Private root must be outside Git")
    if backup and not apply:
        raise ValueError("Backup requires apply")
    if apply and (not label or re.fullmatch(r"[A-Za-z0-9_-]{1,64}", label) is None):
        raise ValueError("Apply requires a safe fresh label")
    for directory in (root, *(root / name for name in DIRECTORIES)):
        if directory.is_symlink() or (directory.exists() and not directory.is_dir()):
            raise ValueError("Unsafe layout directory")
    manifest_path = root / "manifests" / f"layout-{label}.json"
    backup_path = root / "backups" / f"layout-{label}.zip"
    if apply:
        for output in (manifest_path, backup_path):
            if output.exists() or output.is_symlink():
                raise FileExistsError("Use a fresh label")
        _directory(root)
        for directory in DIRECTORIES:
            _directory(root / directory)
    entries = [
        _entry(root, downloads, directory, name, pin, apply) for directory, name, pin in ARTIFACTS
    ]
    report = {
        "version": "private-artifact-layout-v1",
        "scope": "REGISTERED_ARTIFACTS_ONLY",
        "mode": "COPY" if apply else "PLAN",
        "entries": entries,
        "excluded": ["learner databases", "v2-research tree", "unregistered files"],
    }
    if apply:
        _exclusive(
            manifest_path,
            (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8"),
        )
        if backup:
            _backup(root, backup_path, manifest_path, entries)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--downloads", type=Path, default=Path.home() / "Downloads")
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--label")
    parser.add_argument("--backup", action="store_true")
    args = parser.parse_args(argv)
    try:
        report = organize(
            args.root, args.downloads, apply=args.apply, label=args.label, backup=args.backup
        )
    except (OSError, ValueError, zipfile.BadZipFile) as exc:
        sys.stderr.write(f"Private layout failed ({type(exc).__name__}); inspect local files.\n")
        return 1
    for entry in report["entries"]:
        print(f"{entry['status']}: {entry['path']}")
    return int(any(e["status"] in ("CONFLICT", "PIN_MISMATCH") for e in report["entries"]))


if __name__ == "__main__":
    raise SystemExit(main())
