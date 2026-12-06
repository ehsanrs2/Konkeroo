"""Evaluate lexical shadow selection on disposable scripted learner histories."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_context_bank import _load
from english_exam.m4_events import LearnerEventStore
from english_exam.m4_priority_shadow import compare

VERSION = "lexical-shadow-evaluation-v1"
NOW = 1_700_000_000
LEARNER = "shadow-evaluation"
SCENARIOS = ("fresh", "mixed", "weak_cluster", "overdue_backlog")
BUDGETS = ((0, 0), (2, 5), (10, 10), (20, 20))
WINDOWS = (0, 10, 40)


def _plan(catalog, scenario):
    ordered = sorted(catalog, key=lambda item: item.key)
    if scenario == "fresh":
        return []
    if scenario == "mixed":
        ratings = ("again", "hard", "good", "easy")
        return [(item, ratings[i % len(ratings)], NOW - 600) for i, item in enumerate(ordered[:12])]
    if scenario == "weak_cluster":
        groups = {}
        for item in ordered:
            groups.setdefault(item.cluster_id, []).append(item)
        group = next((items for items in groups.values() if len(items) > 1), None)
        return [] if group is None else [(group[0], "again", NOW)]
    if scenario == "overdue_backlog":
        return [(item, "again", NOW - 600) for item in ordered[:24]]
    raise ValueError("Unknown scripted scenario")


def _summary(result):
    baseline = result["baseline_new"]
    candidate = result["candidate_new"]
    old, new = set(baseline), set(candidate)
    if len(old) != len(baseline) or len(new) != len(candidate):
        raise ValueError("Duplicate selected unit identity")
    if result["window"] == 0 and baseline != candidate:
        raise ValueError("Zero-window identity control failed")
    if len(baseline) > result["new_limit"] or len(candidate) > result["new_limit"]:
        raise ValueError("New-item budget exceeded")
    if result["due_count"] > result["due_limit"]:
        raise ValueError("Due budget exceeded")
    return {
        "due_limit": result["due_limit"],
        "new_limit": result["new_limit"],
        "window": result["window"],
        "selected_due": result["due_count"],
        "baseline_new_count": len(baseline),
        "candidate_new_count": len(candidate),
        "shared_new_count": len(old & new),
        "union_new_count": len(old | new),
        "removed_count": len(old - new),
        "added_count": len(new - old),
        "baseline_mapped_count": result["baseline_mapped_count"],
        "candidate_mapped_count": result["candidate_mapped_count"],
        "same_order": baseline == candidate,
        "same_members": old == new,
    }


def evaluate(content, content_pin, profile, profile_pin, review_pin, audit_pin):
    """Create only temporary histories; never open a real learner database."""
    # Check the profile even if no scenario can be populated.
    _load(profile, profile_pin)
    scenarios = []
    with TemporaryDirectory(prefix="konkeroo-shadow-") as directory:
        for scenario in SCENARIOS:
            path = Path(directory) / f"{scenario}.sqlite3"
            store = LearnerEventStore(content, content_pin, path)
            try:
                catalog = store.adaptive_catalog(review_pin, audit_pin)
                plan = _plan(catalog, scenario)
                for index, (item, rating, at) in enumerate(plan):
                    attempt = store.begin(LEARNER, f"script-{index}", *item.key)
                    attempt.record_attempt()
                    attempt.reveal()
                    attempt.complete(rating, at)
                before = tuple(store.history(LEARNER))
                cases = []
                for due_limit, new_limit in BUDGETS:
                    baseline = None
                    for window in WINDOWS:
                        result = compare(
                            store,
                            LEARNER,
                            NOW,
                            profile_path=profile,
                            profile_sha256=profile_pin,
                            review_sha256=review_pin,
                            audit_sha256=audit_pin,
                            due_limit=due_limit,
                            new_limit=new_limit,
                            window=window,
                        )
                        if baseline is None:
                            baseline = (result["baseline_new"], result["due_count"])
                        elif baseline != (result["baseline_new"], result["due_count"]):
                            raise ValueError("Baseline changed between windows")
                        if result["event_count"] != len(before):
                            raise ValueError("Unexpected event count")
                        cases.append(_summary(result))
                if tuple(store.history(LEARNER)) != before:
                    raise ValueError("Comparison mutated scripted history")
                status = "EVALUATED"
                if scenario != "fresh" and not plan:
                    status = "NO_SCRIPTABLE_HISTORY"
                scenarios.append(
                    {
                        "scenario": scenario,
                        "eligible_units": len(catalog),
                        "scripted_events": len(before),
                        "status": status,
                        "cases": cases,
                    }
                )
            finally:
                store.close()
    return {
        "version": VERSION,
        "status": "SHADOW_ONLY_SCRIPTED_HISTORIES",
        "snapshot_sha256": content_pin,
        "profile_sha256": profile_pin,
        "review_sha256": review_pin,
        "audit_sha256": audit_pin,
        "now": NOW,
        "scenarios": scenarios,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "profile"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for name in ("content", "profile", "review", "audit"):
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = evaluate(
            args.content,
            args.content_sha256,
            args.profile,
            args.profile_sha256,
            args.review_sha256,
            args.audit_sha256,
        )
        data = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode("utf-8")
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError, RuntimeError) as exc:
        sys.stderr.write(f"Shadow evaluation failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print("Created aggregate scripted shadow report; no real learner history used.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
