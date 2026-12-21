"""Reproduce the local R1 knowledge checkpoint and disposable pilot continuity check."""

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam import m4_revision_smoke
from english_exam.m4_context_catalog import bind_context_catalog
from english_exam.m4_events import LearnerEventStore

SENSE_PIN = "626c14a5bdc2c5d8dc00b15b18e1917e44e932848d4967a8339e68c7b9bb4e75"
STRUCTURAL_PIN = "737781081e6d3632fead5b526c39563b2127b389f1df499840713e567a731465"
SEMANTIC_REVIEW_PIN = "d8599a11567d4d1db82e633e88a514ccd7316c1f071df8cc010aaf5ae7ada31a"
CONTENT_PIN = "5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a"
V1_PIN = "01659e4eee7649671420d94a6eeaad2e3386357eae2003791ae1c351a58a0a75"
V2_PIN = "62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c"
REVIEW_PIN = "e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b"
AUDIT_PIN = "22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158"


def pinned_json(path: Path, expected: str) -> dict:
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Digest mismatch for {path.name}")
    return json.loads(data)


def knowledge_counts(artifacts: Path) -> dict[str, int]:
    report = pinned_json(artifacts / "tatoeba-sense-evidence-r1.json", SENSE_PIN)
    ledger = pinned_json(artifacts / "oewn-affix-review-ledger-r1.json", report["ledger_sha256"])
    profiles = pinned_json(
        artifacts / "tatoeba-sense-profiles-r1-draft.json", report["profile_sha256"]
    )
    candidates = report["candidates"]
    ids = {(r["headword"], r["english"]["sentence_id"]) for r in candidates}
    lessons = {r["lesson_id"]: r["headword"] for r in ledger["lesson_drafts"]}
    rankings = report["lesson_rankings"]
    if {r["lesson_id"]: r["headword"] for r in rankings} != lessons or len(rankings) != len(
        lessons
    ):
        raise ValueError("Lesson ranking coverage mismatch")
    for row in rankings:
        if row["profile_present"] != (row["lesson_id"] in profiles) or any(
            (row["headword"], entry["sentence_id"]) not in ids for entry in row["shortlist"]
        ):
            raise ValueError("Unresolved profile or candidate reference")
    return {
        "candidate_rows": len(candidates),
        "lesson_drafts": len(lessons),
        "drafts_with_shortlists": sum(bool(r["shortlist"]) for r in rankings),
        "shortlisted_references": sum(len(r["shortlist"]) for r in rankings),
    }


def _shortlist_keys(report: dict) -> set[tuple[str, int, str]]:
    texts = {
        (r["headword"], r["english"]["sentence_id"]): r["english"]["text"]
        for r in report["candidates"]
    }
    return {
        (row["lesson_id"], entry["sentence_id"], texts[(row["headword"], entry["sentence_id"])])
        for row in report["lesson_rankings"]
        for entry in row["shortlist"]
    }


def compare_review(sense: dict, structural: dict, review: dict) -> dict:
    """Compare exact lesson/sentence/text matches against historical provisional decisions."""
    if sense["ledger_sha256"] != structural["ledger_sha256"] or (
        sense["ledger_sha256"] != review["inputs"]["ledger_sha256"]
    ):
        raise ValueError("Rankings and review use different lesson ledgers")

    sense_keys = _shortlist_keys(sense)
    structural_keys = _shortlist_keys(structural)
    decisions = Counter()
    cells = {key: Counter() for key in ("both", "structural_only", "sense_only", "neither")}
    shared = sense_keys & structural_keys
    seen = set()
    for row in review["reviews"]:
        result = row["assistant_review"]
        english = row["source_candidate"]["english"]
        key = (result["evaluated_lesson_id"], english["sentence_id"], english["text"])
        decision = result["decision"]
        if key in seen or decision not in {"RECOMMEND", "RESERVE", "REJECT"}:
            raise ValueError("Duplicate or unknown provisional review")
        seen.add(key)
        decisions[decision] += 1
        if key in shared:
            cell = "both"
        elif key in structural_keys:
            cell = "structural_only"
        elif key in sense_keys:
            cell = "sense_only"
        else:
            cell = "neither"
        cells[cell][decision] += 1

    return {
        "scope": "historical_provisional_overlap",
        "review_decisions": dict(decisions),
        "structural_shortlist": len(structural_keys),
        "sense_shortlist": len(sense_keys),
        "shared_shortlist": len(shared),
        "review_overlap": {key: dict(counts) for key, counts in cells.items()},
    }


def context_counts(root: Path) -> dict[str, int]:
    directory = root / "contextual"
    bank_pin = "aa7855a83eee4021c99a31f1144603f81c242a7acb874808a56c011d90892808"
    bank = pinned_json(directory / "konkeroo_context_lesson_bank_private_rebuild_r1.json", bank_pin)
    review = pinned_json(
        directory / "konkeroo_context_followup_private_rebuild_r1.json",
        "df3d051b3405acff097953ef315e07150ebf976736ba5d3e14607ee5bdb4c4f5",
    )
    transfer = pinned_json(
        directory / "konkeroo_context_transfer_private_rebuild_r1.json",
        "b404e9f72254e418ecf5a1c3d9dd55b42f8cb1de370ddf625142ccd227142edb",
    )
    with TemporaryDirectory(prefix="konkeroo-context-check-") as work:
        store = LearnerEventStore(
            root / "konkeroo_m4_sense_reviewed.sqlite3", CONTENT_PIN, Path(work) / "learner.db"
        )
        try:
            entries = bind_context_catalog(
                bank,
                review,
                bank_pin,
                snapshot=store.snapshot_sha256,
                units=store.adaptive_catalog(REVIEW_PIN, AUDIT_PIN),
                transfer=transfer,
            )
        finally:
            store.close()
    return {
        "pending_context_entries": len(entries),
        "pending_transfer_probes": sum(entry.transfer is not None for entry in entries),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--compare-review", action="store_true")
    parser.add_argument("--check-context", action="store_true")
    args = parser.parse_args(argv)
    root = args.root
    artifacts = root / "artifacts"
    try:
        counts = knowledge_counts(artifacts)
        if args.check_context:
            counts.update(context_counts(root))
        if args.compare_review:
            comparison = compare_review(
                pinned_json(artifacts / "tatoeba-sense-evidence-r1.json", SENSE_PIN),
                pinned_json(
                    artifacts / "tatoeba-ranked-english-lesson-evidence-r1.json", STRUCTURAL_PIN
                ),
                pinned_json(
                    artifacts / "tatoeba-private-semantic-review-r3-draft.json", SEMANTIC_REVIEW_PIN
                ),
            )
            print(json.dumps(comparison, sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Private knowledge checkpoint failed ({type(exc).__name__}).\n")
        return 1
    print(json.dumps(counts, sort_keys=True))
    return m4_revision_smoke.main(
        [
            "--content",
            str(root / "konkeroo_m4_sense_reviewed.sqlite3"),
            "--content-sha256",
            CONTENT_PIN,
            "--previous",
            str(root / "rubrics/konkeroo_m4_rubrics_private_v1.json"),
            "--previous-sha256",
            V1_PIN,
            "--expanded",
            str(root / "rubrics/konkeroo_m4_rubrics_private_v2.json"),
            "--expanded-sha256",
            V2_PIN,
            "--review-sha256",
            REVIEW_PIN,
            "--audit-sha256",
            AUDIT_PIN,
        ]
    )


if __name__ == "__main__":
    raise SystemExit(main())
