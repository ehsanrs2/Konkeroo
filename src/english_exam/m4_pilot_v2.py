"""Opt-in local interactive retrieval pilot; provisional evidence, not mastery."""

import argparse
import hashlib
import json
import sqlite3
import sys
import time
from collections import Counter
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import cast
from uuid import uuid4

from english_exam import m4_exam_activity, m4_family, m4_reviewed_context
from english_exam.m4_achievements import AwardScope, DayPolicy
from english_exam.m4_adaptive import AdaptiveQueue, build_adaptive_queue
from english_exam.m4_assessment import normalize_fa
from english_exam.m4_delayed_recall import delayed_recall
from english_exam.m4_evidence import EvidenceEventStore, RecordedEvidence, RecordedRetrievalSession
from english_exam.m4_pilot import SessionConfig
from english_exam.m4_practice import Feedback, Rating
from english_exam.m4_quest_plans import parse_zone, retained_daily_plan
from english_exam.m4_quests import DailyPlan, evaluate_from_store
from english_exam.m4_scheduler import replay_state
from english_exam.m4_session_tools import budget, phrase_practice, phrases, tracked
from english_exam.m4_unit_exam_evidence import curriculum_features, validate_profile

Read = Callable[[str], str]
Write = Callable[[str], None]
_RATINGS = {
    "a": "again",
    "h": "hard",
    "g": "good",
    "e": "easy",
    "again": "again",
    "hard": "hard",
    "good": "good",
    "easy": "easy",
}
_MATCH_LABELS = {
    "matched": "Matches provisional accepted answers",
    "known_incorrect": "Matches a known incorrect rubric answer",
    "unknown": "Unknown; not necessarily incorrect",
    None: "No automatic typed assessment",
}
_CHOICE_LABELS = {
    "not_shown": "Choices not shown",
    "correct": "Correct assisted recognition",
    "incorrect": "Incorrect assisted choice",
    "abstained": "Abstained after choices were shown",
}


def _choose(read: Read, write: Write, prompt: str, choices: tuple[str, ...]) -> str:
    while True:
        command = read(prompt).strip().lower()
        if command in choices or command == ":quit":
            return command
        write("Invalid command; try again or enter :quit.")


def _attempt(session: RecordedRetrievalSession, read: Read, write: Write) -> bool:
    while True:
        response = read(
            "Type an answer, or enter :mental (mental recall), :skip (unknown), :quit: "
        )
        command = response.strip().lower()
        if command == ":quit":
            return False
        if command == ":mental":
            session.attempt("mental")
            return True
        if command == ":skip":
            session.attempt("abstained")
            return True
        if response.lstrip().startswith("::"):
            response = response.lstrip()[1:]
        elif command.startswith(":"):
            write("Invalid command; use :: for text starting with a colon.")
            continue
        if not normalize_fa(response):
            write("Empty answer; type an answer or enter :skip.")
            continue
        session.attempt("typed", response)
        return True


def _show_feedback(write: Write, feedback: Feedback) -> None:
    write(f"Provisional answer: {feedback.expected_answer}")
    if feedback.explanation.strip() != feedback.expected_answer.strip():
        write(f"Explanation: {feedback.explanation}")
    for caveat in feedback.caveats:
        write(f"Caveat: {caveat}")
    write(f"Self-rating guidance: {feedback.grading_guidance}")


def _retrieve(
    session: RecordedRetrievalSession,
    has_choices: bool,
    read: Read,
    write: Write,
    feedback_write: Write,
) -> bool:
    if not _attempt(session, read, write):
        return False
    commands = (":reveal", ":choices") if has_choices else (":reveal",)
    prompt = (
        "Initial attempt recorded; :reveal (feedback), :choices, :quit: "
        if has_choices
        else "Initial attempt recorded; no reviewed choices. :reveal or :quit: "
    )
    command = _choose(read, write, prompt, commands)
    if command == ":quit":
        return False
    if command == ":choices":
        choices = session.show_choices()
        numbers = {str(i): choice.choice_id for i, choice in enumerate(choices, 1)}
        for i, choice in enumerate(choices, 1):
            write(f"{i}. {choice.text}")
        selected = _choose(read, write, "Choose 1–4, :skip or :quit: ", (*numbers, ":skip"))
        if selected == ":quit":
            return False
        session.choose(numbers.get(selected))
    result = session.reveal()
    write = feedback_write
    _show_feedback(write, result.feedback)
    aliases = [
        alias
        for alias in result.accepted
        if alias.strip() != result.feedback.expected_answer.strip()
    ]
    if aliases:
        write("Other provisional accepted answers: " + " | ".join(aliases))
    write(f"Initial recall: {_MATCH_LABELS[result.typed_match]}")
    write(f"Choice outcome: {_CHOICE_LABELS[result.choice_outcome]}")
    return True


def _queue(
    store: EvidenceEventStore,
    config: SessionConfig,
    now: int,
    *,
    interleave_activity_types: bool = True,
) -> AdaptiveQueue:
    return build_adaptive_queue(
        store,
        config.learner_id,
        now,
        review_sha256=config.review_sha256,
        audit_sha256=config.audit_sha256,
        due_limit=config.due_limit,
        new_limit=config.new_limit,
        diversify_unit_types=interleave_activity_types,
    )


def _priority_reason(unit: str, features: dict | None, exam_evidence: dict | None = None) -> str:
    reasons = []
    if exam_evidence is not None:
        questions = exam_evidence["source_questions"]
        if questions:
            sections = ", ".join(
                f"{section} {count}"
                for section, count in sorted(exam_evidence["section_counts"].items())
            )
            refs = [row["question_id"] for row in questions[:4]]
            reference_text = ", ".join(refs)
            if len(questions) > len(refs):
                reference_text += f", and {len(questions) - len(refs)} more"
            reasons.append(
                f"Source-linked exam questions: {len(questions)} across "
                f"{len(exam_evidence['year_counts'])} years ({sections}); "
                f"question IDs: {reference_text}."
            )
            pending = sum(
                row["question_review_status"] == "PENDING_OWNER_REVIEW" for row in questions
            )
            if pending:
                reasons.append(f"{pending} linked question records remain pending review.")
        else:
            reasons.append("No direct source-question link is recorded in this snapshot.")
    if features is not None:
        years = features["year_counts"]
        reasons.append(
            f"Exact surface evidence: {sum(years.values())} occurrences across "
            f"{len(years)} exam years."
        )
    if not reasons:
        reasons.append("Curriculum evidence unavailable for this unit.")
    reasons.append("Selected by the current queue.")
    return " ".join(reasons)


def _progress(write: Write, queue: AdaptiveQueue) -> None:
    p = queue.progress
    write(
        f"Reviewed units: {p.reviewed}/{p.eligible} | Due: {p.due} | "
        f"New: {p.new} | Committed self-ratings: {p.events}"
    )
    write(
        f"Latest self-rating per unit: again={p.latest_again}, hard={p.latest_hard}, "
        f"good={p.latest_good}, easy={p.latest_easy}"
    )


def _evidence_summary(write: Write, records: tuple[RecordedEvidence, ...], total: int) -> None:
    modes = Counter(item.evidence.attempt_mode for item in records)
    typed = Counter(item.evidence.typed_match for item in records)
    choices = Counter(item.evidence.choice_outcome for item in records)
    write(
        f"Evidence-bearing events: {len(records)} | Self-ratings without evidence: {total - len(records)}"
    )
    write(
        f"Attempt mode: typed={modes['typed']}, mental={modes['mental']}, "
        f"abstained={modes['abstained']}"
    )
    write(
        f"Typed answer: matched={typed['matched']}, known_incorrect={typed['known_incorrect']}, "
        f"unknown={typed['unknown']}"
    )
    write(
        f"Choices: correct={choices['correct']}, incorrect={choices['incorrect']}, "
        f"abstained={choices['abstained']}, not_shown={choices['not_shown']}"
    )


def _due_text(timestamp: int) -> str:
    utc = datetime.fromtimestamp(timestamp, tz=UTC)
    try:
        return f"Local time: {utc.astimezone().isoformat()}"
    except (OverflowError, OSError, ValueError):
        return f"UTC (local time unavailable): {utc.isoformat()}"


def run_session(
    store: EvidenceEventStore,
    config: SessionConfig,
    *,
    read: Read,
    write: Write,
    clock: Callable[[], int],
    priority_features: dict | None = None,
    priority_exam_evidence: dict | None = None,
    interleave_activity_types: bool = True,
    previews=(),
    family=(),
    phrase_items=(),
    study_seconds=None,
    exams=(),
    reviewed=(),
) -> int:
    """Plan a due-first session; persist only completed assessments."""
    queue = _queue(store, config, clock(), interleave_activity_types=interleave_activity_types)
    initial = store.evidence_history(config.learner_id)
    write("Konkeroo V2 | Private practice; provisional evidence, not mastery")
    write(f"Queue policy: {queue.adaptive_version}")
    _progress(write, queue)
    planned = [(item.artifact_sha256, item.unit_id, "Review") for item in queue.due] + [
        (item.artifact_sha256, item.unit_id, "New") for item in queue.new
    ]
    if study_seconds is not None:
        types = {
            u.key: u.unit_type
            for u in store.adaptive_catalog(config.review_sha256, config.audit_sha256)
        }
        planned, left = budget(planned, study_seconds, types)
        deferred = queue.progress.due - sum(x[2] == "Review" for x in planned)
        if deferred:
            reviewed = exams = phrase_items = family = previews = ()
        for name, cost in (("reviewed", 75), ("exam", 180), ("phrase", 60), ("context", 120)):
            enabled = {
                "reviewed": reviewed,
                "exam": exams,
                "phrase": phrase_items,
                "context": family or previews,
            }[name]
            if enabled and left >= cost:
                left -= cost
            elif enabled:
                write(f"Deferred {name} for time budget.")
                if name == "reviewed":
                    reviewed = ()
                elif name == "exam":
                    exams = ()
                elif name == "phrase":
                    phrase_items = ()
                else:
                    family = previews = ()
        write(
            f"Estimated {study_seconds - left}s of {study_seconds}s. Due deferred: {deferred}. Scheduled slots: {len(planned)}"
        )

    def display(kind, revision):
        return tracked(store, config.learner_id, write, clock, kind, revision)

    due_count = sum(category == "Review" for _, _, category in planned)
    write(f"Session: {due_count} review and {len(planned) - due_count} new. Exit: :quit")
    try:
        for index, (artifact, unit, category) in enumerate(planned, 1):
            if reviewed and index == len(queue.due) + 1:
                if not m4_reviewed_context.practice(
                    reviewed, store, config.learner_id, read, write, clock
                ):
                    break
                reviewed = ()
            event_id = str(uuid4())
            write(f"[{index}/{len(planned)}] {category}")
            if category == "New":
                write(
                    _priority_reason(
                        unit,
                        None
                        if priority_features is None
                        else priority_features.get((artifact, unit)),
                        None
                        if priority_exam_evidence is None
                        else priority_exam_evidence.get((artifact, unit)),
                    )
                )
            rev = artifact + "/" + unit + "/" + store.catalog_sha256
            if store.has_rubric(artifact, unit):
                retrieval = store.begin_retrieval(config.learner_id, event_id, artifact, unit)
                write(f"Provisional rubric | {retrieval.prompt.unit_type}")
                display("prompt", rev)(retrieval.prompt.text)
                if not _retrieve(
                    retrieval,
                    store.has_choices(artifact, unit),
                    read,
                    display("retrieval_support", rev),
                    display("feedback", rev),
                ):
                    break
                session = retrieval
            else:
                legacy = store.begin(config.learner_id, event_id, artifact, unit)
                write(f"No rubric; self-rating only | {legacy.prompt.unit_type}")
                display("prompt", rev)(legacy.prompt.text)
                command = _choose(
                    read,
                    write,
                    "After mental recall, enter :mental, :skip (unknown), or :quit: ",
                    (":mental", ":skip"),
                )
                if command == ":quit":
                    break
                legacy.record_attempt()
                _show_feedback(display("feedback", rev), legacy.reveal())
                session = legacy
            command = _choose(
                read,
                write,
                "Rate initial recall, not the choice outcome: "
                "a/again, h/hard, g/good, e/easy, :quit: ",
                tuple(_RATINGS),
            )
            if command == ":quit":
                break
            session.complete(cast("Rating", _RATINGS[command]), clock())
            state = next(
                item
                for item in replay_state(store, config.learner_id)
                if (item.artifact_sha256, item.unit_id) == (artifact, unit)
            )
            write(f"Saved. Next review ({_due_text(state.due_at)})")
        else:
            if (
                reviewed
                and queue.progress.due == len(queue.due)
                and not m4_reviewed_context.practice(
                    reviewed, store, config.learner_id, read, write, clock
                )
            ):
                exams = ()
            if exams:
                m4_exam_activity.practice(exams, store, config.learner_id, read, write, clock)
            if phrase_items:
                phrase_practice(phrase_items, store, config.learner_id, read, write, clock)
            if family:
                m4_family.practice(family, store, config.learner_id, read, write, clock)
            elif previews:
                from english_exam.m4_context_pilot import session_preview

                session_preview(previews, store, config.learner_id, read, write, clock)
    except (EOFError, KeyboardInterrupt):
        write("Session stopped. Only committed self-ratings are retained.")
    summary_config = SessionConfig(
        config.learner_id, config.review_sha256, config.audit_sha256, 0, 0
    )
    final = _queue(store, summary_config, clock(), interleave_activity_types=False)
    records = store.evidence_history(config.learner_id)
    completed = final.progress.events - queue.progress.events
    write(f"Completed session ratings: {completed}/{len(planned)}")
    write("Evidence recorded this session:")
    _evidence_summary(write, records[len(initial) :], completed)
    write("Cumulative summary for this learner and content snapshot:")
    _progress(write, final)
    _evidence_summary(write, records, final.progress.events)
    context = Counter(
        (row.activity, row.outcome) for row in store.contextual_history(config.learner_id)
    )
    for (activity, outcome), count in sorted(context.items()):
        write(
            f"Provisional context self-assessments across revisions | {activity} {outcome}: {count}"
        )
    outcomes = Counter(
        (kind, outcome)
        for _, kind, outcome, _ in store.family_history(config.learner_id)
        if kind != "exposure"
    )
    outcomes.update(
        ("context_rubric", result) for _, result, _ in store.context_attempts(config.learner_id)
    )
    outcomes.update(
        ("exam_recognition", result) for _, _, result, _ in store.exam_history(config.learner_id)
    )
    outcomes.update(
        ("phrase_completion", result) for _, result, _ in store.phrase_history(config.learner_id)
    )
    for (activity, result), count in sorted(outcomes.items()):
        write(f"Separate activity evidence across revisions | {activity} {result}: {count}")
    delayed = delayed_recall(store.history(config.learner_id), records)
    write(
        f"Repeat reviews after at least 24h | Typed matches: {delayed.matched}, "
        f"known incorrect: {delayed.known_incorrect}, unknown: {delayed.unknown}, "
        f"without typed assessment: {delayed.ungraded}"
    )
    for kind, progress in final.by_kind:
        write(f"{kind}: reviewed {progress.reviewed}/{progress.eligible}, due {progress.due}")
    return completed


def _limit(value: str) -> int:
    result = int(value)
    if result < 0:
        raise argparse.ArgumentTypeError("Expected a nonnegative limit")
    return result


def _now() -> int:
    return int(time.time())


def _write(message: str) -> None:
    sys.stdout.write(message + "\n")


def _quest_summary(store: EvidenceEventStore, plan: DailyPlan, now: int) -> None:
    result = evaluate_from_store(store, plan, now)
    label = {
        "review": "Review",
        "explore": "Optional exploration",
        "rest": "Rest; no penalty",
        "off": "Off",
    }[plan.kind]
    state = " | Day ended; no penalty" if result.expired else ""
    if result.reached:
        state += " | Completed"
    _write(f"Daily quest ({label}): {result.completed}/{result.target}{state}")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    parser.add_argument("--content-sha256", required=True)
    parser.add_argument("--learner-db", type=Path, required=True)
    parser.add_argument("--learner-id", required=True)
    parser.add_argument("--review-sha256", required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--catalog", type=Path, required=True)
    parser.add_argument("--catalog-sha256", required=True)
    parser.add_argument("--due-limit", type=_limit, default=20)
    parser.add_argument("--new-limit", type=_limit, default=10)
    parser.add_argument(
        "--no-interleave-activity-types",
        action="store_true",
        help="Use the compatibility activity ordering for new units.",
    )
    parser.add_argument(
        "--allow-migration",
        action="store_true",
        help="Close old clients; back up and verify restore first.",
    )
    parser.add_argument("--unit-profile", type=Path)
    parser.add_argument("--unit-profile-sha256")
    parser.add_argument("--exam-profile", type=Path)
    parser.add_argument("--exam-profile-sha256")
    parser.add_argument(
        "--exam-practice",
        action="store_true",
        help="Opt into separate exam recognition history in this learner file",
    )
    parser.add_argument("--context-review", type=Path)
    parser.add_argument("--context-review-sha256")
    parser.add_argument("--study-seconds", type=int)
    parser.add_argument("--phrase-practice", action="store_true")
    parser.add_argument("--family-practice", action="store_true")
    parser.add_argument("--preview-dir", type=Path)
    parser.add_argument("--quest-dir", type=Path)
    parser.add_argument("--zone", type=parse_zone, action="append")
    parser.add_argument("--quest-limit", type=int, choices=range(11))
    args = parser.parse_args(argv)
    if (args.context_review is None) != (args.context_review_sha256 is None) or (
        args.context_review is not None and args.preview_dir is None
    ):
        parser.error("Context review requires a decision file, its pinned digest and --preview-dir")
    if (args.unit_profile is None) != (args.unit_profile_sha256 is None):
        parser.error("Both unit-profile path and digest are required")
    if (args.exam_profile is None) != (args.exam_profile_sha256 is None):
        parser.error("Both exam-profile path and digest are required")
    if args.quest_dir is not None and not args.zone:
        parser.error("--quest-dir requires explicit --zone")
    if args.quest_dir is None and (args.zone or args.quest_limit is not None):
        parser.error("--zone and --quest-limit require --quest-dir")
    config = SessionConfig(
        args.learner_id, args.review_sha256, args.audit_sha256, args.due_limit, args.new_limit
    )
    try:
        policy = DayPolicy(tuple(args.zone)) if args.zone else None
        if args.learner_db.resolve() == args.catalog.resolve() or (
            args.learner_db.exists()
            and args.catalog.exists()
            and args.learner_db.samefile(args.catalog)
        ):
            raise ValueError("Learner database and catalog must be separate")
        if args.allow_migration:
            # Preflight pins, mapping and learner ID before touching the working learner DB.
            with TemporaryDirectory() as directory:
                check = EvidenceEventStore(
                    args.content,
                    args.content_sha256,
                    Path(directory) / "preflight.db",
                    args.catalog,
                    args.catalog_sha256,
                )
                try:
                    _queue(check, config, _now())
                finally:
                    check.close()
        store = EvidenceEventStore(
            args.content,
            args.content_sha256,
            args.learner_db,
            args.catalog,
            args.catalog_sha256,
            allow_migration=args.allow_migration,
        )
        try:
            plan = None
            if args.quest_dir is not None and policy is not None:
                scope = AwardScope(
                    args.learner_id, store.snapshot_sha256, args.review_sha256, args.audit_sha256
                )
                plan = retained_daily_plan(
                    store,
                    scope,
                    policy,
                    _now(),
                    args.quest_dir,
                    start_limit=5 if args.quest_limit is None else args.quest_limit,
                )
                if plan is not None:
                    _quest_summary(store, plan, _now())
            priority_features = None
            priority_exam_evidence = None
            if args.unit_profile is not None:
                blob = args.unit_profile.read_bytes()
                if hashlib.sha256(blob).hexdigest() != args.unit_profile_sha256:
                    raise ValueError("Unit profile digest mismatch")
                profile = json.loads(blob)
                if (
                    profile.get("version") != "unit-lexical-candidates-v1"
                    or profile.get("snapshot_sha256") != store.snapshot_sha256
                    or profile.get("review_sha256") != args.review_sha256
                    or profile.get("audit_sha256") != args.audit_sha256
                ):
                    raise ValueError("Unit profile pins do not match this session")
                priority_features = {
                    (row["artifact_sha256"], row["unit_id"]): row["surface_features"]
                    for row in profile["units"]
                    if row["status"] == "exact_label_candidate"
                }
            if args.exam_profile is not None:
                blob = args.exam_profile.read_bytes()
                if hashlib.sha256(blob).hexdigest() != args.exam_profile_sha256:
                    raise ValueError("Exam evidence profile digest mismatch")
                profile = json.loads(blob)
                catalog_units = store.adaptive_catalog(args.review_sha256, args.audit_sha256)
                priority_exam_evidence = validate_profile(
                    profile,
                    store.snapshot_sha256,
                    args.review_sha256,
                    args.audit_sha256,
                    {item.key for item in catalog_units},
                )
                if "catalog_version" in profile:
                    if priority_features is not None:
                        raise ValueError("Curriculum already includes lexical evidence")
                    priority_features = curriculum_features(profile, catalog_units, store)
            previews = ()
            if args.preview_dir is not None:
                from english_exam.m4_context_catalog import load_previews

                if (
                    args.exam_profile is None
                    or profile.get("catalog_version")
                    not in (
                        "private-curriculum-v2",
                        "private-curriculum-v3",
                        "private-curriculum-v4",
                        "private-curriculum-v5",
                    )
                    or not profile.get("previews")
                ):
                    raise ValueError("Preview requires a bound curriculum")
                previews = load_previews(
                    args.preview_dir, store.snapshot_sha256, catalog_units, profile["previews"]
                )
            phrase_items = ()
            if args.phrase_practice:
                if not previews or profile["catalog_version"] != "private-curriculum-v5":
                    raise ValueError("Phrase practice requires V5 previews")
                phrase_items = phrases(previews)
                if not phrase_items or profile["phrases"] != phrase_items:
                    raise ValueError("Phrase mismatch")
            family = ()
            if args.family_practice:
                if (
                    not previews
                    or args.context_review is not None
                    or profile.get("catalog_version")
                    not in ("private-curriculum-v4", "private-curriculum-v5")
                ):
                    raise ValueError("Family practice needs V4 previews without reviewed mode")
                family = m4_family.build(previews)
                if not family or family != profile["family"]:
                    raise ValueError("Family revision mismatch")
            reviewed = ()
            if args.context_review is not None:
                reviewed = m4_reviewed_context.bind(
                    previews,
                    store.snapshot_sha256,
                    args.context_review.read_bytes(),
                    args.context_review_sha256,
                )
                previews = ()
            exams = ()
            if args.exam_practice:
                if args.exam_profile is None or profile.get("catalog_version") not in (
                    "private-curriculum-v3",
                    "private-curriculum-v4",
                    "private-curriculum-v5",
                ):
                    raise ValueError("Exam practice requires curriculum v3")
                exams = m4_exam_activity.build_activities(args.content, store.snapshot_sha256)
                if m4_exam_activity.manifest(exams) != profile["exam_practice"]:
                    raise ValueError("Exam activity revision mismatch")
            run_session(
                store,
                config,
                previews=previews,
                family=family,
                phrase_items=phrase_items,
                study_seconds=args.study_seconds,
                exams=exams,
                reviewed=reviewed,
                read=input,
                write=_write,
                clock=_now,
                priority_features=priority_features,
                priority_exam_evidence=priority_exam_evidence,
                interleave_activity_types=not args.no_interleave_activity_types,
            )
            if plan is not None:
                _quest_summary(store, plan, _now())
        finally:
            store.close()
    except (KeyError, ValueError, TypeError, OSError, sqlite3.Error) as exc:
        # Do not echo arbitrary private text, paths or SQLite messages into logs.
        sys.stderr.write(
            f"Konkeroo V2 error ({type(exc).__name__}): "
            "Check configuration, hashes, migration permission or storage. "
            "No automatic fallback to the legacy mode. "
            "For schema V1 or V2 migration, back up first; then use --allow-migration.\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
