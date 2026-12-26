"""Run pinned private knowledge validation and deterministic core evaluations."""

import argparse
import contextlib
import hashlib
import io
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam import m4_core_check
from english_exam.m4_context_evaluation import build_packet
from english_exam.m4_core_check import CONTENT_PIN, V1_PIN, V2_PIN, pinned_json
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_priority_queue_eval import PROFILE_PIN
from english_exam.m4_priority_sequential import evaluate as evaluate_sequential
from english_exam.m4_unit_exam_evidence import (
    build_profile as build_exam_profile,
)
from english_exam.m4_unit_exam_evidence import (
    validate_profile as validate_exam_profile,
)
from english_exam.m4_unit_priority_benchmark import benchmark as benchmark_unit_priority

SENSE_PIN = m4_core_check.SENSE_PIN
STRUCTURAL_PIN = m4_core_check.STRUCTURAL_PIN
VERSION = "private-core-pipeline-v1"


def _encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _write_or_reuse(base: Path, payload: bytes) -> tuple[Path, str]:
    """Reuse byte-identical versioned output or create a new private revision."""
    for revision in range(1, 1000):
        path = base if revision == 1 else base.with_name(f"{base.stem}-r{revision}{base.suffix}")
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if path.read_bytes() == payload:
                os.chmod(path, 0o600)
                return path, "reused"
            continue
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
        return path, "created"
    raise FileExistsError(f"No free versioned output name for {base.name}")


def _discover(root: Path) -> dict:
    artifacts = root / "artifacts"
    inputs = {
        "sense_evidence": (artifacts / "tatoeba-sense-evidence-r1.json", SENSE_PIN),
        "structural_evidence": (
            artifacts / "tatoeba-ranked-english-lesson-evidence-r1.json",
            STRUCTURAL_PIN,
        ),
        "content": (root / "konkeroo_m4_sense_reviewed.sqlite3", CONTENT_PIN),
        "rubric_v1": (root / "rubrics/konkeroo_m4_rubrics_private_v1.json", V1_PIN),
        "rubric_v2": (root / "rubrics/konkeroo_m4_rubrics_private_v2.json", V2_PIN),
        "unit_lexical_profile": (
            root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json",
            PROFILE_PIN,
        ),
    }
    found = {}
    for name, (path, expected) in inputs.items():
        raw = path.read_bytes()
        actual = _digest(raw)
        if actual != expected:
            raise ValueError(f"Pinned input mismatch: {name}")
        found[name] = {"sha256": actual, "size_bytes": len(raw)}
    # Validate dynamic transitive pins from the ledger/profile graph as well.
    sense = pinned_json(inputs["sense_evidence"][0], SENSE_PIN)
    ledger_path = artifacts / "oewn-affix-review-ledger-r1.json"
    ledger = pinned_json(ledger_path, sense["ledger_sha256"])
    found["lesson_ledger"] = {
        "sha256": sense["ledger_sha256"],
        "size_bytes": ledger_path.stat().st_size,
    }
    profile_path = artifacts / "tatoeba-sense-profiles-r1-draft.json"
    pinned_json(profile_path, sense["profile_sha256"])
    found["sense_profiles"] = {
        "sha256": sense["profile_sha256"],
        "size_bytes": profile_path.stat().st_size,
    }
    if not ledger.get("lesson_drafts"):
        raise ValueError("Pinned lesson ledger is empty")
    return found


def run(root: Path, output_dir: Path, *, now: int, sessions: int, seeds: int) -> dict:
    """Validate inputs, run integration checks, then build or reuse evaluations."""
    discovered = _discover(root)
    output_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(output_dir, 0o700)
    with (
        contextlib.redirect_stdout(io.StringIO()) as stdout,
        contextlib.redirect_stderr(io.StringIO()) as stderr,
    ):
        status = m4_core_check.main(["--root", str(root), "--compare-review", "--check-context"])
    if status != 0:
        raise ValueError(f"Pinned knowledge continuity check failed: {stderr.getvalue().strip()}")
    check_lines = stdout.getvalue().splitlines()
    if len(check_lines) < 3:
        raise ValueError("Knowledge check returned an incomplete report")

    sense = pinned_json(root / "artifacts/tatoeba-sense-evidence-r1.json", SENSE_PIN)
    structural = pinned_json(
        root / "artifacts/tatoeba-ranked-english-lesson-evidence-r1.json", STRUCTURAL_PIN
    )
    ledger = pinned_json(
        root / "artifacts/oewn-affix-review-ledger-r1.json", sense["ledger_sha256"]
    )
    packet, membership = build_packet(sense, structural, ledger, per_stratum=40)
    packet_path, packet_state = _write_or_reuse(
        output_dir / "context-evaluation-blind-v1.json", _encoded(packet)
    )
    key_path, key_state = _write_or_reuse(
        output_dir / "context-evaluation-blind-v1.json.key", _encoded(membership)
    )

    sequential = evaluate_sequential(root, now, sessions, seeds)
    sequential_path, sequential_state = _write_or_reuse(
        output_dir / "sequential-shadow-v1.json", _encoded(sequential)
    )
    exam_profile = build_exam_profile(
        root / "konkeroo_m4_sense_reviewed.sqlite3",
        CONTENT_PIN,
        m4_core_check.REVIEW_PIN,
        m4_core_check.AUDIT_PIN,
    )
    with TemporaryDirectory(prefix="konkeroo-exam-profile-check-") as temp_dir:
        store = EvidenceEventStore(
            root / "konkeroo_m4_sense_reviewed.sqlite3",
            CONTENT_PIN,
            Path(temp_dir) / "disposable.db",
            root / "rubrics/konkeroo_m4_rubrics_private_v2.json",
            V2_PIN,
        )
        try:
            units = store.adaptive_catalog(m4_core_check.REVIEW_PIN, m4_core_check.AUDIT_PIN)
            eligible_keys = {item.key for item in units}
            lexical = pinned_json(
                root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json", PROFILE_PIN
            )
            catalog = {
                **exam_profile,
                "catalog_version": "private-curriculum-v1",
                "rubric_sha256": V2_PIN,
                "unit_profile_sha256": PROFILE_PIN,
                "units": [dict(row) for row in exam_profile["units"]],
            }
            features = {(row["artifact_sha256"], row["unit_id"]): row for row in lexical["units"]}
            if set(features) != eligible_keys or len(features) != len(lexical["units"]):
                raise ValueError("Lexical coverage mismatch")
            for row in catalog["units"]:
                key = (row["artifact_sha256"], row["unit_id"])
                row["curriculum"] = {
                    **features[key],
                    "eligibility": "PRIVATE_PILOT_ONLY",
                    "assessment": "provisional_rubric" if store.has_rubric(*key) else "self_rating",
                }
            from english_exam.m4_unit_exam_evidence import curriculum_features

            curriculum_features(catalog, units, store)
        finally:
            store.close()
    validate_exam_profile(
        exam_profile,
        CONTENT_PIN,
        m4_core_check.REVIEW_PIN,
        m4_core_check.AUDIT_PIN,
        eligible_keys,
    )
    unit_priority = benchmark_unit_priority(root)
    unit_priority_path, unit_priority_state = _write_or_reuse(
        output_dir / "unit-priority-chronological-v1.json", _encoded(unit_priority)
    )
    exam_profile_path, exam_profile_state = _write_or_reuse(
        output_dir / "unit-exam-evidence-v1.json", _encoded(exam_profile)
    )
    catalog_path, catalog_state = _write_or_reuse(
        output_dir / "private-curriculum-v1.json", _encoded(catalog)
    )
    report = {
        "version": VERSION,
        "status": "PRIVATE_CHECKPOINT_PASSED",
        "inputs": discovered,
        "knowledge_check": {
            "status": "passed",
            "stdout_sha256": _digest("\n".join(check_lines).encode()),
            "line_count": len(check_lines),
            "counts": json.loads(check_lines[1]),
        },
        "outputs": {
            "curriculum": {
                "path": catalog_path.name,
                "state": catalog_state,
                "sha256": _digest(catalog_path.read_bytes()),
                "eligible_units": len(eligible_keys),
            },
            "blind_context_packet": {
                "path": packet_path.name,
                "sha256": _digest(packet_path.read_bytes()),
                "rows": len(packet["rows"]),
                "state": packet_state,
            },
            "blind_context_membership_key": {
                "path": key_path.name,
                "sha256": _digest(key_path.read_bytes()),
                "rows": len(membership["rows"]),
                "state": key_state,
            },
            "sequential_shadow": {
                "path": sequential_path.name,
                "sha256": _digest(sequential_path.read_bytes()),
                "paired_runs": len(sequential["pairs"]),
                "state": sequential_state,
            },
            "unit_exam_evidence": {
                "path": exam_profile_path.name,
                "sha256": _digest(exam_profile_path.read_bytes()),
                "eligible_units": exam_profile["eligible_units"],
                "units_with_source_questions": exam_profile["units_with_source_questions"],
                "source_question_links": exam_profile["source_question_links"],
                "state": exam_profile_state,
            },
            "unit_priority_chronological": {
                "path": unit_priority_path.name,
                "sha256": _digest(unit_priority_path.read_bytes()),
                "heldout_years": len(unit_priority["years"]),
                "state": unit_priority_state,
            },
        },
        "output_permissions": {
            "directory_mode": stat.S_IMODE(output_dir.stat().st_mode),
            "files_mode": "0600",
        },
        "limits": [
            "Blind packet is unreviewed and does not approve lessons.",
            "Scheduler replay uses fixed synthetic feedback, not learner outcomes.",
            "The command validates and evaluates pinned inputs; it does not regenerate source-derived knowledge artifacts.",
        ],
    }
    report_path, report_state = _write_or_reuse(
        output_dir / "core-pipeline-run-v1.json", _encoded(report)
    )
    return {"report": report_path.name, "report_state": report_state, **report}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.home() / "konkeroo-private/evaluation/core-pipeline",
    )
    parser.add_argument("--now", type=int, default=1797840000)
    parser.add_argument("--sessions", type=int, default=30)
    parser.add_argument("--seeds", type=int, default=100)
    args = parser.parse_args(argv)
    try:
        result = run(
            args.root, args.output_dir, now=args.now, sessions=args.sessions, seeds=args.seeds
        )
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(
            f"Private core pipeline failed ({type(exc).__name__}). Check local pins.\n"
        )
        return 1
    print(
        json.dumps(
            {"report": result["report"], "status": result["status"], "outputs": result["outputs"]},
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
