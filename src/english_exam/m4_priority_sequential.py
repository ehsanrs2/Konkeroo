"""Paired synthetic closed-loop replay of adaptive-v1 and lexical-range shadow."""

import argparse
import hashlib
import json
import os
import sqlite3
import statistics
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_adaptive import _queue_from_history as _project_queue
from english_exam.m4_core_check import AUDIT_PIN, CONTENT_PIN, REVIEW_PIN
from english_exam.m4_events import LearnerEvent
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_priority_queue_eval import PROFILE_PIN
from english_exam.m4_priority_shadow import MAX_WINDOW, _features, _load, _reorder
from english_exam.m4_scheduler import MAX_EPOCH

V2_PIN = "62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c"
SCENARIOS = ("empty", "sparse_due", "overdue_backlog")
POLICIES = ("adaptive_v1", "lexical_range_shadow")


def _seed_history(catalog, seed, scenario, now, snapshot):
    if scenario == "empty":
        return ()
    fraction = 0.1 if scenario == "sparse_due" else 0.2
    keys = sorted(catalog, key=lambda key: hashlib.sha256(f"{seed}:{key}".encode()).digest())
    selected = keys[: round(len(keys) * fraction)]
    when = now - (86400 if scenario == "sparse_due" else 3600)
    rating = "good" if scenario == "sparse_due" else "again"
    return tuple(
        LearnerEvent(
            i + 1,
            f"seed-{scenario}-{seed}-{i}",
            "simulation",
            snapshot,
            key[0],
            key[1],
            when,
            rating,
        )
        for i, key in enumerate(selected)
    )


def simulate(catalog, features, history, *, snapshot, now, sessions, policy):
    """Replay paired deterministic feedback; return engineering-proxy outcomes."""
    if type(sessions) is not int or not 1 <= sessions <= 365:
        raise ValueError("sessions must be between 1 and 365")
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    events = tuple(history)
    mapped_seen = set()
    all_seen = set()
    due_backlog = []
    selected_due = 0
    selected_new = 0
    mapped_new = 0
    year_span_sum = 0
    mapped_selection_count = 0
    for session in range(sessions):
        at = now + session * 86400
        order = None
        if policy == "lexical_range_shadow":
            order = lambda candidates, difficulty: _reorder(
                candidates, difficulty, features, MAX_WINDOW
            )
        queue = _queue_from_history(catalog, events, snapshot, at, order)
        due_backlog.append(queue.progress.due)
        selected_due += len(queue.due)
        selected_new += len(queue.new)
        selected = [catalog[(state.artifact_sha256, state.unit_id)] for state in queue.due]
        selected.extend(queue.new)
        for item in selected:
            all_seen.add(item.key)
            if item.key in features:
                mapped_seen.add(item.key)
                year_span_sum += features[item.key][0]
                mapped_selection_count += 1
        mapped_new += sum(item.key in features for item in queue.new)
        append = []
        for item in selected:
            append.append(
                LearnerEvent(
                    len(events) + len(append) + 1,
                    f"{policy}-{session}-{len(append)}",
                    "simulation",
                    snapshot,
                    item.artifact_sha256,
                    item.unit_id,
                    at,
                    "good",
                )
            )
        events += tuple(append)
    return {
        "policy": policy,
        "sessions": sessions,
        "unique_selected_units": len(all_seen),
        "unique_mapped_units": len(mapped_seen),
        "selected_due_reviews": selected_due,
        "selected_new_units": selected_new,
        "mapped_new_units": mapped_new,
        "mean_due_backlog": statistics.mean(due_backlog),
        "max_due_backlog": max(due_backlog),
        "mean_exam_year_span_of_mapped_selections": (
            year_span_sum / mapped_selection_count if mapped_selection_count else None
        ),
    }


def _queue_from_history(catalog, events, snapshot, now, candidate_order):
    return _project_queue(
        catalog,
        events,
        "simulation",
        snapshot,
        now,
        review_sha256=REVIEW_PIN,
        audit_sha256=AUDIT_PIN,
        due_limit=20,
        new_limit=10,
        candidate_order=candidate_order,
    )


def evaluate(root: Path, now: int, sessions: int, seeds: int) -> dict:
    content = root / "corpus/konkeroo_m4_sense_reviewed.sqlite3"
    rubric = root / "rubrics/konkeroo_m4_rubrics_private_v2.json"
    profile_path = root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json"
    for path, digest in ((content, CONTENT_PIN), (rubric, V2_PIN), (profile_path, PROFILE_PIN)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Digest mismatch: {path.name}")
    profile = _load(profile_path, PROFILE_PIN)
    pairs = []
    with TemporaryDirectory(prefix="konkeroo-sequential-shadow-") as temp:
        store = EvidenceEventStore(content, CONTENT_PIN, Path(temp) / "catalog.db", rubric, V2_PIN)
        try:
            catalog = {item.key: item for item in store.adaptive_catalog(REVIEW_PIN, AUDIT_PIN)}
            features = _features(profile, catalog, CONTENT_PIN, REVIEW_PIN, AUDIT_PIN)
        finally:
            store.close()
    for scenario in SCENARIOS:
        for seed in range(seeds):
            initial = _seed_history(catalog, seed, scenario, now, CONTENT_PIN)
            outputs = {
                policy: simulate(
                    catalog,
                    features,
                    initial,
                    snapshot=CONTENT_PIN,
                    now=now,
                    sessions=sessions,
                    policy=policy,
                )
                for policy in POLICIES
            }
            pairs.append(
                {"scenario": scenario, "seed": seed, "initial_event_count": len(initial), **outputs}
            )
    summaries = {}
    for scenario in SCENARIOS:
        rows = [row for row in pairs if row["scenario"] == scenario]
        summaries[scenario] = {}
        for metric in (
            "unique_selected_units",
            "unique_mapped_units",
            "selected_due_reviews",
            "selected_new_units",
            "mapped_new_units",
            "mean_due_backlog",
        ):
            deltas = [
                row["lexical_range_shadow"][metric] - row["adaptive_v1"][metric] for row in rows
            ]
            summaries[scenario][metric + "_paired_delta_mean"] = statistics.mean(deltas)
            summaries[scenario][metric + "_paired_delta_min"] = min(deltas)
            summaries[scenario][metric + "_paired_delta_max"] = max(deltas)
    return {
        "version": "adaptive-sequential-shadow-eval-v1",
        "status": "PRIVATE_SYNTHETIC_CLOSED_LOOP_SHADOW_ONLY",
        "input_pins": {
            "content": CONTENT_PIN,
            "rubric": V2_PIN,
            "profile": PROFILE_PIN,
            "review": REVIEW_PIN,
            "audit": AUDIT_PIN,
        },
        "design": {
            "paired_initial_histories": True,
            "sessions_per_pair": sessions,
            "seeds_per_scenario": seeds,
            "scenarios": list(SCENARIOS),
            "due_limit": 20,
            "new_limit": 10,
            "feedback": "fixed synthetic good rating for each selected due or new unit",
            "interpretation": "Deterministic scheduling behavior only; synthetic feedback is not learner performance or educational efficacy.",
        },
        "features_mapped": len(features),
        "eligible_units": len(catalog),
        "paired_summary": summaries,
        "pairs": pairs,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--now", type=int, default=1797840000)
    parser.add_argument("--sessions", type=int, default=30)
    parser.add_argument("--seeds", type=int, default=10)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if type(args.now) is not int or not 0 <= args.now <= MAX_EPOCH:
            raise ValueError("Invalid epoch")
        if type(args.seeds) is not int or not 1 <= args.seeds <= 100:
            raise ValueError("seeds must be between 1 and 100")
        report = evaluate(args.root, args.now, args.sessions, args.seeds)
        encoded = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
        fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(encoded)
        print(
            json.dumps(
                {
                    "eligible_units": report["eligible_units"],
                    "features_mapped": report["features_mapped"],
                    "paired_runs": len(report["pairs"]),
                    "summary": report["paired_summary"],
                },
                sort_keys=True,
            )
        )
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(
            f"Sequential evaluation failed ({type(exc).__name__}). Check private inputs.\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
