"""Private fixed-budget adaptive-v1 and lexical-shadow queue comparison."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_core_check import AUDIT_PIN, CONTENT_PIN, REVIEW_PIN
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_priority_shadow import compare

PROFILE_PIN = "f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7"
V2_PIN = "62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c"
BUDGETS = (10, 20, 40, 80)


def evaluate(root: Path, now: int) -> dict:
    content = root / "corpus/konkeroo_m4_sense_reviewed.sqlite3"
    catalog = root / "rubrics/konkeroo_m4_rubrics_private_v2.json"
    profile = root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json"
    for path, pin in ((content, CONTENT_PIN), (catalog, V2_PIN), (profile, PROFILE_PIN)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != pin:
            raise ValueError(f"Digest mismatch: {path.name}")
    result = []
    with TemporaryDirectory(prefix="konkeroo-queue-eval-") as directory:
        for budget in BUDGETS:
            store = EvidenceEventStore(
                content, CONTENT_PIN, Path(directory) / f"learner-{budget}.db", catalog, V2_PIN
            )
            try:
                comparison = compare(
                    store,
                    "disposable-empty-history",
                    now,
                    profile_path=profile,
                    profile_sha256=PROFILE_PIN,
                    review_sha256=REVIEW_PIN,
                    audit_sha256=AUDIT_PIN,
                    due_limit=0,
                    new_limit=budget,
                )
            finally:
                store.close()
            baseline = comparison.pop("baseline_new")
            candidate = comparison.pop("candidate_new")
            result.append(
                {
                    **comparison,
                    "baseline_mapped": comparison["baseline_mapped_count"],
                    "candidate_mapped": comparison["candidate_mapped_count"],
                    "baseline_units": len(baseline),
                    "candidate_units": len(candidate),
                }
            )
    return {
        "version": "adaptive-fixed-budget-shadow-eval-v1",
        "status": "PRIVATE_SHADOW_ONLY",
        "snapshot_sha256": CONTENT_PIN,
        "profile_sha256": PROFILE_PIN,
        "review_sha256": REVIEW_PIN,
        "audit_sha256": AUDIT_PIN,
        "history": "empty disposable learner",
        "budgets": result,
        "interpretation": "Selection overlap and lexical evidence coverage only; no learning utility claim.",
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--now", type=int, default=1797840000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = evaluate(args.root, args.now)
        data = json.dumps(report, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Queue evaluation failed ({type(exc).__name__}). Check private inputs.\n")
        return 1
    print(json.dumps(report["budgets"], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
