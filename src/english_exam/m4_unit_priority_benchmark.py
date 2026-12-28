"""Chronological held-out source-question coverage for eligible learning units."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_adaptive import _queue_from_history
from english_exam.m4_core_check import AUDIT_PIN, CONTENT_PIN, REVIEW_PIN
from english_exam.m4_events import LearnerEventStore
from english_exam.m4_priority_queue_eval import PROFILE_PIN
from english_exam.m4_priority_shadow import _features, _load
from english_exam.m4_unit_exam_evidence import build_profile, validate_profile

VERSION = "unit-priority-chronological-benchmark-v1"
HOLDOUT_YEARS = (1402, 1403, 1404, 1405)
BUDGETS = (10, 25, 50, 100, 250)
POLICIES = ("source_anchor_count", "lexical_range")
NOW = 1_798_000_000


def train_signals(exam_questions, lexical_feature, test_year):
    """Derive ranking values using strictly pre-test-year observations only."""
    source = [row for row in exam_questions if row["year"] < test_year]
    years = {row["year"] for row in source}
    lexical_years = {}
    if lexical_feature is not None:
        lexical_years = {
            year: count
            for year, count in lexical_feature["year_counts"].items()
            if int(year) < test_year
        }
    return {
        "source_question_count": len(source),
        "source_year_count": len(years),
        "lexical_occurrences": sum(lexical_years.values()),
        "lexical_year_count": len(lexical_years),
    }


def rank_order(candidates, signals, policy):
    if policy == "source_anchor_count":
        key = lambda item: (
            -signals[item.key]["source_question_count"],
            -signals[item.key]["source_year_count"],
            item.key,
        )
    elif policy == "lexical_range":
        key = lambda item: (
            -signals[item.key]["lexical_year_count"],
            -signals[item.key]["lexical_occurrences"],
            -signals[item.key]["source_question_count"],
            -signals[item.key]["source_year_count"],
            item.key,
        )
    else:
        raise ValueError("Unknown chronological policy")
    return sorted(candidates, key=key)


def _coverage(selected_keys, source_by_unit, test_year, full_questions):
    selected_questions = {
        row["question_id"]
        for key in selected_keys
        for row in source_by_unit[key]
        if row["year"] == test_year
    }
    by_section = {}
    by_status = {}
    for section in ("vocabulary", "cloze", "reading"):
        count = len(
            {
                row["question_id"]
                for key in selected_keys
                for row in source_by_unit[key]
                if row["year"] == test_year and row["section"] == section
            }
        )
        if count:
            by_section[section] = count
    for status in ("OWNER_CONFIRMED_TRANSCRIPTION", "PENDING_OWNER_REVIEW"):
        count = len(
            {
                row["question_id"]
                for key in selected_keys
                for row in source_by_unit[key]
                if row["year"] == test_year and row["question_review_status"] == status
            }
        )
        if count:
            by_status[status] = count
    return {
        "linked_questions_covered": len(selected_questions),
        "linked_questions_available": len(full_questions),
        "coverage_fraction": len(selected_questions) / len(full_questions)
        if full_questions
        else None,
        "sections_covered": by_section,
        "review_states_covered": by_status,
    }


def evaluate(catalog, exam_profile, lexical_profile, test_year, budgets=BUDGETS):
    """Compare two transparent ranking baselines on one held-out exam year."""
    source_by_unit = {
        (row["artifact_sha256"], row["unit_id"]): row["source_questions"]
        for row in exam_profile["units"]
    }
    lexical_by_key = {
        (row["artifact_sha256"], row["unit_id"]): row for row in lexical_profile["units"]
    }
    signals = {
        key: train_signals(
            source_by_unit[key],
            lexical_by_key[key]["surface_features"]
            if lexical_by_key[key]["status"] == "exact_label_candidate"
            else None,
            test_year,
        )
        for key in catalog
    }
    candidate_keys = {
        key
        for key, row in signals.items()
        if row["source_question_count"] or row["lexical_occurrences"]
    }
    full_questions = {
        row["question_id"]
        for questions in source_by_unit.values()
        for row in questions
        if row["year"] == test_year
    }
    coverable_questions = {
        row["question_id"]
        for key in candidate_keys
        for row in source_by_unit[key]
        if row["year"] == test_year
    }
    policy_results = {}
    for policy in POLICIES:
        policy_results[policy] = {}
        for budget in budgets:

            def order(candidates, _difficulty, selected_policy=policy):
                available = [item for item in candidates if item.key in candidate_keys]
                return rank_order(available, signals, selected_policy)

            queue = _queue_from_history(
                catalog,
                (),
                "chronological-benchmark",
                exam_profile["snapshot_sha256"],
                NOW,
                review_sha256=REVIEW_PIN,
                audit_sha256=AUDIT_PIN,
                due_limit=0,
                new_limit=budget,
                candidate_order=order,
            )
            selected = [item.key for item in queue.new]
            policy_results[policy][str(budget)] = {
                "selected_units": len(selected),
                "candidate_pool": len(candidate_keys),
                "source_question_coverage": _coverage(
                    selected, source_by_unit, test_year, full_questions
                ),
                "candidate_ceiling": {
                    "coverable_linked_questions": len(coverable_questions),
                    "all_linked_questions": len(full_questions),
                },
            }
    training_years = sorted(
        {
            question["year"]
            for questions in source_by_unit.values()
            for question in questions
            if question["year"] < test_year
        }
    )
    return {
        "test_year": test_year,
        "training_years": training_years,
        "eligible_units": len(catalog),
        "training_supported_candidates": len(candidate_keys),
        "heldout_linked_questions": len(full_questions),
        "candidate_ceiling_linked_questions": len(coverable_questions),
        "policies": policy_results,
    }


def benchmark(root: Path) -> dict:
    content = root / "konkeroo_m4_sense_reviewed.sqlite3"
    lexical_path = root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json"
    for path, digest in ((content, CONTENT_PIN), (lexical_path, PROFILE_PIN)):
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(f"Pinned input mismatch: {path.name}")
    lexical = _load(lexical_path, PROFILE_PIN)
    exam = build_profile(content, CONTENT_PIN, REVIEW_PIN, AUDIT_PIN)
    with TemporaryDirectory(prefix="konkeroo-chronological-units-") as temp_dir:
        store = LearnerEventStore(content, CONTENT_PIN, Path(temp_dir) / "catalog.db")
        try:
            catalog = {item.key: item for item in store.adaptive_catalog(REVIEW_PIN, AUDIT_PIN)}
            _features(lexical, catalog, CONTENT_PIN, REVIEW_PIN, AUDIT_PIN)
            validate_profile(exam, CONTENT_PIN, REVIEW_PIN, AUDIT_PIN, set(catalog))
        finally:
            store.close()
    years = [evaluate(catalog, exam, lexical, year) for year in HOLDOUT_YEARS]
    return {
        "version": VERSION,
        "status": "RETROSPECTIVE_CHRONOLOGICAL_HOLDOUT",
        "input_pins": {
            "content": CONTENT_PIN,
            "unit_lexical_profile": PROFILE_PIN,
            "review": REVIEW_PIN,
            "audit": AUDIT_PIN,
        },
        "design": {
            "training_cutoff": "strictly before held-out year",
            "heldout_years": list(HOLDOUT_YEARS),
            "budgets": list(BUDGETS),
            "policies": list(POLICIES),
            "selection": "current queue duplicate-cluster and duplicate-prompt constraints, due limit zero",
            "interpretation": "Source-linked question coverage only; retrospective corpus split, not learner utility or prospective exam performance.",
        },
        "years": years,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = benchmark(args.root)
        data = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
        fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(f"Unit priority benchmark failed ({type(exc).__name__}). Check pins.\n")
        return 1
    print(
        json.dumps(
            {
                "years": len(report["years"]),
                "eligible_units": report["years"][0]["eligible_units"],
                "heldout_linked_questions": {
                    str(row["test_year"]): row["heldout_linked_questions"]
                    for row in report["years"]
                },
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
