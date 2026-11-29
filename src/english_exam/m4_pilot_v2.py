"""Opt-in local interactive retrieval pilot; provisional evidence, not mastery."""

import argparse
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

from english_exam.m4_achievements import AwardScope, DayPolicy
from english_exam.m4_adaptive import AdaptiveQueue, build_adaptive_queue
from english_exam.m4_assessment import normalize_fa
from english_exam.m4_evidence import EvidenceEventStore, RecordedEvidence, RecordedRetrievalSession
from english_exam.m4_pilot import SessionConfig
from english_exam.m4_practice import Feedback, Rating
from english_exam.m4_quest_plans import parse_zone, retained_daily_plan
from english_exam.m4_quests import DailyPlan, evaluate_from_store
from english_exam.m4_scheduler import replay_state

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
    "matched": "مطابق پاسخ‌های پذیرفته‌شده موقت",
    "known_incorrect": "مطابق پاسخ نادرست ثبت‌شده در Rubric",
    "unknown": "ناشناخته؛ لزوماً نادرست نیست",
    None: "بدون ارزیابی خودکار پاسخ تایپی",
}
_CHOICE_LABELS = {
    "not_shown": "گزینه‌ها نمایش داده نشدند",
    "correct": "بازشناسی درست با کمک گزینه‌ها",
    "incorrect": "انتخاب نادرست با کمک گزینه‌ها",
    "abstained": "بدون انتخاب پس از نمایش گزینه‌ها",
}


def _choose(read: Read, write: Write, prompt: str, choices: tuple[str, ...]) -> str:
    while True:
        command = read(prompt).strip().lower()
        if command in choices or command == ":quit":
            return command
        write("دستور نامعتبر است؛ دوباره تلاش کنید یا :quit را وارد کنید.")


def _attempt(session: RecordedRetrievalSession, read: Read, write: Write) -> bool:
    while True:
        response = read("پاسخ تایپی یا :mental (یادآوری ذهنی)، :skip (نمی‌دانم)، :quit: ")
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
            write("دستور نامعتبر است؛ برای متن شروع‌شده با : از :: استفاده کنید.")
            continue
        if not normalize_fa(response):
            write("پاسخ خالی است؛ پاسخ بنویسید یا :skip را وارد کنید.")
            continue
        session.attempt("typed", response)
        return True


def _show_feedback(write: Write, feedback: Feedback) -> None:
    write(f"پاسخ پیشنهادی: {feedback.expected_answer}")
    if feedback.explanation.strip() != feedback.expected_answer.strip():
        write(f"توضیح: {feedback.explanation}")
    for caveat in feedback.caveats:
        write(f"ملاحظه: {caveat}")
    write(f"راهنمای خودارزیابی: {feedback.grading_guidance}")


def _retrieve(
    session: RecordedRetrievalSession, has_choices: bool, read: Read, write: Write
) -> bool:
    if not _attempt(session, read, write):
        return False
    commands = (":reveal", ":choices") if has_choices else (":reveal",)
    prompt = (
        "تلاش اولیه ثبت شد؛ :reveal (بازخورد)، :choices (گزینه‌ها)، :quit: "
        if has_choices
        else "تلاش اولیه ثبت شد؛ گزینه بازبینی‌شده موجود نیست. :reveal یا :quit: "
    )
    command = _choose(read, write, prompt, commands)
    if command == ":quit":
        return False
    if command == ":choices":
        choices = session.show_choices()
        numbers = {str(i): choice.choice_id for i, choice in enumerate(choices, 1)}
        for i, choice in enumerate(choices, 1):
            write(f"{i}. {choice.text}")
        selected = _choose(read, write, "انتخاب 1 تا 4، :skip یا :quit: ", (*numbers, ":skip"))
        if selected == ":quit":
            return False
        session.choose(numbers.get(selected))
    result = session.reveal()
    _show_feedback(write, result.feedback)
    aliases = [
        alias
        for alias in result.accepted
        if alias.strip() != result.feedback.expected_answer.strip()
    ]
    if aliases:
        write("پاسخ‌های پذیرفته‌شده موقت دیگر: " + " | ".join(aliases))
    write(f"یادآوری اولیه: {_MATCH_LABELS[result.typed_match]}")
    write(f"نتیجه گزینه‌ها: {_CHOICE_LABELS[result.choice_outcome]}")
    return True


def _queue(store: EvidenceEventStore, config: SessionConfig, now: int) -> AdaptiveQueue:
    return build_adaptive_queue(
        store,
        config.learner_id,
        now,
        review_sha256=config.review_sha256,
        audit_sha256=config.audit_sha256,
        due_limit=config.due_limit,
        new_limit=config.new_limit,
    )


def _progress(write: Write, queue: AdaptiveQueue) -> None:
    p = queue.progress
    write(
        f"واحدهای مرورشده: {p.reviewed}/{p.eligible} | سررسید: {p.due} | "
        f"جدید: {p.new} | خودارزیابی ثبت‌شده: {p.events}"
    )
    write(
        f"آخرین خودارزیابی هر واحد: again={p.latest_again}, hard={p.latest_hard}, "
        f"good={p.latest_good}, easy={p.latest_easy}"
    )


def _evidence_summary(write: Write, records: tuple[RecordedEvidence, ...], total: int) -> None:
    modes = Counter(item.evidence.attempt_mode for item in records)
    typed = Counter(item.evidence.typed_match for item in records)
    choices = Counter(item.evidence.choice_outcome for item in records)
    write(f"رویداد دارای شواهد: {len(records)} | خودارزیابی بدون شواهد: {total - len(records)}")
    write(
        f"نوع تلاش: typed={modes['typed']}, mental={modes['mental']}, "
        f"abstained={modes['abstained']}"
    )
    write(
        f"پاسخ تایپی: matched={typed['matched']}, known_incorrect={typed['known_incorrect']}, "
        f"unknown={typed['unknown']}"
    )
    write(
        f"گزینه‌ها: correct={choices['correct']}, incorrect={choices['incorrect']}, "
        f"abstained={choices['abstained']}, not_shown={choices['not_shown']}"
    )


def _due_text(timestamp: int) -> str:
    utc = datetime.fromtimestamp(timestamp, tz=UTC)
    try:
        return f"زمان محلی: {utc.astimezone().isoformat()}"
    except (OverflowError, OSError, ValueError):
        return f"UTC (زمان محلی در دسترس نیست): {utc.isoformat()}"


def run_session(
    store: EvidenceEventStore,
    config: SessionConfig,
    *,
    read: Read,
    write: Write,
    clock: Callable[[], int],
) -> int:
    """Use the unchanged fixed adaptive queue; persist only completed assessments."""
    queue = _queue(store, config, clock())
    initial = store.evidence_history(config.learner_id)
    write("Konkeroo V2 | تمرین خصوصی؛ شواهد موقت، نه تأیید تسلط")
    _progress(write, queue)
    planned = [(item.artifact_sha256, item.unit_id, "مرور") for item in queue.due] + [
        (item.artifact_sha256, item.unit_id, "جدید") for item in queue.new
    ]
    write(f"جلسه: {len(queue.due)} مرور و {len(queue.new)} جدید. خروج: :quit")
    try:
        for index, (artifact, unit, category) in enumerate(planned, 1):
            event_id = str(uuid4())
            write(f"[{index}/{len(planned)}] {category}")
            if store.has_rubric(artifact, unit):
                retrieval = store.begin_retrieval(config.learner_id, event_id, artifact, unit)
                write(f"Rubric موقت | {retrieval.prompt.unit_type}")
                write(retrieval.prompt.text)
                if not _retrieve(retrieval, store.has_choices(artifact, unit), read, write):
                    break
                session = retrieval
            else:
                legacy = store.begin(config.learner_id, event_id, artifact, unit)
                write(f"بدون Rubric؛ فقط خودارزیابی | {legacy.prompt.unit_type}")
                write(legacy.prompt.text)
                command = _choose(
                    read,
                    write,
                    "پس از یادآوری ذهنی :mental، یا :skip (نمی‌دانم)، :quit: ",
                    (":mental", ":skip"),
                )
                if command == ":quit":
                    break
                legacy.record_attempt()
                _show_feedback(write, legacy.reveal())
                session = legacy
            command = _choose(
                read,
                write,
                "خودارزیابی یادآوری اولیه، نه نتیجه گزینه‌ها: "
                "a/again (دوباره)، h/hard (سخت)، g/good (خوب)، e/easy (آسان)، :quit: ",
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
            write(f"ثبت شد. مرور بعدی ({_due_text(state.due_at)})")
    except (EOFError, KeyboardInterrupt):
        write("جلسه متوقف شد. فقط خودارزیابی‌های ثبت‌شده باقی می‌مانند.")
    summary_config = SessionConfig(
        config.learner_id, config.review_sha256, config.audit_sha256, 0, 0
    )
    final = _queue(store, summary_config, clock())
    records = store.evidence_history(config.learner_id)
    completed = final.progress.events - queue.progress.events
    write(f"خودارزیابی‌های تکمیل‌شده جلسه: {completed}/{len(planned)}")
    write("شواهد ثبت‌شده این جلسه:")
    _evidence_summary(write, records[len(initial) :], completed)
    write("خلاصه کل سابقه این یادگیرنده و نسخه محتوا:")
    _progress(write, final)
    _evidence_summary(write, records, final.progress.events)
    for kind, progress in final.by_kind:
        write(f"{kind}: مرورشده {progress.reviewed}/{progress.eligible}، سررسید {progress.due}")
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
        "review": "مرور",
        "explore": "اکتشاف اختیاری",
        "rest": "استراحت؛ بدون جریمه",
        "off": "غیرفعال",
    }[plan.kind]
    state = " | پایان بازه روزانه؛ بدون جریمه" if result.expired else ""
    if result.reached:
        state += " | تکمیل شد"
    _write(f"مأموریت روزانه ({label}): {result.completed}/{result.target}{state}")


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
        "--allow-migration",
        action="store_true",
        help="Close old clients; back up and verify restore first.",
    )
    parser.add_argument("--quest-dir", type=Path)
    parser.add_argument("--zone", type=parse_zone, action="append")
    parser.add_argument("--quest-limit", type=int, choices=range(11))
    args = parser.parse_args(argv)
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
            run_session(store, config, read=input, write=_write, clock=_now)
            if plan is not None:
                _quest_summary(store, plan, _now())
        finally:
            store.close()
    except (ValueError, TypeError, OSError, sqlite3.Error) as exc:
        # Do not echo arbitrary private text, paths or SQLite messages into logs.
        sys.stderr.write(
            f"Konkeroo V2 error ({type(exc).__name__}): "
            "پیکربندی، هش‌ها، مجوز مهاجرت یا ذخیره‌سازی را بررسی کنید. "
            "هیچ جایگزینی خودکار با حالت قبلی انجام نشد. "
            "برای مهاجرت نسخه ۱، ابتدا پشتیبان بگیرید؛ سپس از --allow-migration استفاده کنید.\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
