"""Exercise a pinned append-only rubric revision with disposable learner history."""

import argparse
import hashlib
import sqlite3
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_achievements import DayPolicy, ZoneChange, evaluate_participation
from english_exam.m4_adaptive import build_adaptive_queue
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_pilot import SessionConfig
from english_exam.m4_pilot_v2 import run_session
from english_exam.m4_progression import project_progression
from english_exam.m4_rubrics import load_catalog, validate_extension
from english_exam.m4_scheduler import replay_state

_LEARNER = "disposable-revision-smoke"
_NOW = 701


def _require(condition: bool) -> None:
    if not condition:
        raise ValueError("Revision continuity check failed")


def _projection(store: EvidenceEventStore, config: SessionConfig) -> tuple:
    report = evaluate_participation(
        store,
        _LEARNER,
        DayPolicy((ZoneChange(0, "UTC"),)),
        _NOW,
        review_sha256=config.review_sha256,
        audit_sha256=config.audit_sha256,
    )
    queue = build_adaptive_queue(
        store,
        _LEARNER,
        _NOW,
        review_sha256=config.review_sha256,
        audit_sha256=config.audit_sha256,
        due_limit=2,
        new_limit=0,
    )
    return (
        store.history(_LEARNER),
        store.evidence_history(_LEARNER),
        replay_state(store, _LEARNER),
        queue,
        report,
        project_progression(report),
    )


def _smoke(args, learner_path: Path) -> int:
    previous = load_catalog(
        args.previous, args.previous_sha256, args.content, args.content_sha256
    )
    expanded = load_catalog(
        args.expanded, args.expanded_sha256, args.content, args.content_sha256
    )
    added = validate_extension(previous, expanded)
    _require(added > 0)
    old = previous.records[0].rubric
    new = next(
        item.rubric
        for item in expanded.records
        if previous.find(item.rubric.artifact_sha256, item.rubric.unit_id) is None
    )
    config = SessionConfig(_LEARNER, args.review_sha256, args.audit_sha256, 2, 0)
    common = (args.content, args.content_sha256, learner_path)
    old_args = (*common, args.previous, args.previous_sha256)
    new_args = (*common, args.expanded, args.expanded_sha256)
    unknown = "synthetic revision smoke unknown"
    while old.compare(unknown) != "unknown":
        unknown += " x"
    store = EvidenceEventStore(*old_args)
    try:
        session = store.begin_retrieval(_LEARNER, "old", old.artifact_sha256, old.unit_id)
        session.attempt("typed", unknown)
        session.reveal()
        first = session.complete("again", 100)
        _require(first.evidence.typed_match == "unknown")
        _require(not store.has_rubric(new.artifact_sha256, new.unit_id))
        legacy = store.begin(_LEARNER, "legacy", new.artifact_sha256, new.unit_id)
        legacy.record_attempt()
        legacy.reveal()
        legacy_event = legacy.complete("again", 101)
        before = _projection(store, config)
    finally:
        store.close()

    store = EvidenceEventStore(*new_args)
    try:
        _require(_projection(store, config) == before)
        _require(store.has_rubric(new.artifact_sha256, new.unit_id))
        # Two distinct due units, at 700 and 701 respectively.
        answers = iter([old.accepted[0], ":reveal", "good", new.accepted[0], ":reveal", "good"])

        def read(_prompt: str) -> str:
            return next(answers, ":quit")

        def discard(_message: str) -> None:
            pass

        completed = run_session(store, config, read=read, write=discard, clock=lambda: _NOW)
        _require(completed == 2)
        after = _projection(store, config)
        events, records = after[:2]
        _require(len(events) == 4 and len(records) == 3)
        _require(events[:2] == (first.event, legacy_event) and records[0] == first)
        _require(tuple(item.event for item in records[1:]) == events[2:])
        _require(
            all(
                item.catalog_sha256 == args.expanded_sha256
                and item.evidence.typed_match == "matched"
                and item.evidence.choice_outcome == "not_shown"
                for item in records[1:]
            )
        )
        _require(tuple(item.evidence.rubric_sha256 for item in records[1:]) == (
            old.sha256, new.sha256
        ))
        _require(store.history("other-disposable-learner") == ())
        _require(store.evidence_history("other-disposable-learner") == ())
    finally:
        store.close()

    store = EvidenceEventStore(*new_args)
    try:
        _require(_projection(store, config) == after)
    finally:
        store.close()
    with sqlite3.connect(learner_path) as con:
        _require(con.execute("PRAGMA integrity_check").fetchall() == [("ok",)])
        _require(con.execute("PRAGMA foreign_key_check").fetchall() == [])
    con.close()
    _require(unknown.encode() not in learner_path.read_bytes())
    return added


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("content", "previous", "expanded"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
        parser.add_argument(f"--{flag}-sha256", required=True)
    parser.add_argument("--review-sha256", required=True)
    parser.add_argument("--audit-sha256", required=True)
    args = parser.parse_args(argv)
    try:
        inputs = (
            (args.content, args.content_sha256),
            (args.previous, args.previous_sha256),
            (args.expanded, args.expanded_sha256),
        )
        with TemporaryDirectory(prefix="konkeroo-revision-smoke-") as directory:
            added = _smoke(args, Path(directory) / "learner.db")
        for path, digest in inputs:
            _require(hashlib.sha256(path.read_bytes()).hexdigest() == digest)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Revision smoke failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Append-only additions: {added}")
    print("Continuity passed: 4 events, 3 evidence rows, 2 completed V2 reviews.")
    print("Historical unknown, legacy rating, projections, isolation and input pins preserved.")
    print("Disposable engineering smoke only; not a learning outcome.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
