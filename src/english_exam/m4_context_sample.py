"""Generate a blind, deterministic private sample for comparing context shortlists."""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from english_exam.m4_core_check import SENSE_PIN, STRUCTURAL_PIN, _shortlist_keys, pinned_json


def sample(sense: dict, structural: dict, ledger: dict, per_group: int) -> tuple[dict, dict]:
    """Return prompts and withheld selection membership keyed by the same sample ID."""
    if per_group < 1:
        raise ValueError("Expected a positive sample size")
    if sense["ledger_sha256"] != structural["ledger_sha256"]:
        raise ValueError("Rankings use different lesson ledgers")
    a = _shortlist_keys(sense)
    b = _shortlist_keys(structural)
    lesson_by_id = {row["lesson_id"]: row for row in ledger["lesson_drafts"]}
    rows = {}
    membership = {}
    for group, keys in (("both", a & b), ("sense_only", a - b), ("structural_only", b - a)):
        indexed = sorted(
            (hashlib.sha256(json.dumps(key, ensure_ascii=False).encode()).hexdigest(), key)
            for key in keys
        )
        for identifier, (lesson_id, _sentence_id, sentence) in indexed[:per_group]:
            lesson = lesson_by_id[lesson_id]
            rows[identifier] = {
                "id": identifier,
                "headword": lesson["headword"],
                "pos": lesson["pos"],
                "target_meaning_fa": lesson["meaning_fa"],
                "sentence": sentence,
            }
            membership[identifier] = group
    return {
        "version": "context-shortlist-review-v1",
        "rows": [rows[k] for k in sorted(rows)],
    }, membership


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--per-group", type=int, default=12)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--output", type=Path)
    mode.add_argument("--membership", action="store_true", help="Reveal membership after review")
    args = parser.parse_args(argv)
    try:
        artifacts = args.root / "artifacts"
        sense = pinned_json(artifacts / "tatoeba-sense-evidence-r1.json", SENSE_PIN)
        structural = pinned_json(
            artifacts / "tatoeba-ranked-english-lesson-evidence-r1.json", STRUCTURAL_PIN
        )
        ledger = pinned_json(artifacts / "oewn-affix-review-ledger-r1.json", sense["ledger_sha256"])
        packet, membership = sample(sense, structural, ledger, args.per_group)
        if args.membership:
            print(json.dumps(membership, sort_keys=True))
        else:
            data = json.dumps(packet, sort_keys=True, ensure_ascii=False, indent=2) + "\n"
            fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
            with os.fdopen(fd, "w", encoding="utf-8") as file:
                file.write(data)
            print(f"Blind provisional review rows: {len(packet['rows'])}")
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(f"Sample failed ({type(exc).__name__}). Check private inputs.\n")
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
