"""Private sentence-first review of provisional contextual lessons and transfer probes."""

import argparse
import os
import sqlite3
import sys
import time
from collections import Counter
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_assessment import normalize_fa
from english_exam.m4_context_bank import _load
from english_exam.m4_context_catalog import ContextEntry, bind_context_catalog
from english_exam.m4_events import LearnerEventStore, _identifier
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_session_tools import tracked

_APPLICATION_ID = 0x4B435458
_OUTCOMES = ("recalled", "partial", "missed")
Read = Callable[[str], str]
Write = Callable[[str], None]


def _open_evidence(path: Path) -> sqlite3.Connection:
    fd = os.open(path, os.O_CREAT | os.O_RDWR | os.O_NOFOLLOW, 0o600)
    try:
        if os.fstat(fd).st_mode & 0o077:
            raise ValueError("Context evidence requires an owner-only file")
    finally:
        os.close(fd)
    con = sqlite3.connect(path)
    try:
        with con:
            con.execute("BEGIN IMMEDIATE")
            identity = con.execute("PRAGMA application_id").fetchone()[0]
            version = con.execute("PRAGMA user_version").fetchone()[0]
            if (identity, version) == (0, 0) and not con.execute(
                "SELECT 1 FROM sqlite_schema LIMIT 1"
            ).fetchone():
                con.execute("""
                    CREATE TABLE context_review (
                        sequence INTEGER PRIMARY KEY,
                        learner_id TEXT NOT NULL,
                        snapshot_sha256 TEXT NOT NULL,
                        artifact_sha256 TEXT NOT NULL,
                        unit_id TEXT NOT NULL,
                        bank_sha256 TEXT NOT NULL,
                        followup_sha256 TEXT NOT NULL,
                        probe_sha256 TEXT NOT NULL,
                        activity TEXT NOT NULL CHECK(activity IN ('recall','transfer')),
                        outcome TEXT NOT NULL CHECK(outcome IN ('recalled','partial','missed')),
                        occurred_at INTEGER NOT NULL CHECK(occurred_at >= 0),
                        CHECK((activity = 'recall' AND probe_sha256 = '')
                              OR (activity = 'transfer' AND length(probe_sha256) = 64))
                    )
                """)
                con.execute(
                    "CREATE INDEX context_history ON context_review "
                    "(learner_id, snapshot_sha256, bank_sha256, activity)"
                )
                con.execute(f"PRAGMA application_id={_APPLICATION_ID}")
                con.execute("PRAGMA user_version=1")
            elif (identity, version) != (_APPLICATION_ID, 1):
                raise ValueError("Expected a dedicated context evidence database")
    except BaseException:
        con.close()
        raise
    return con


def _review_activity(
    sentence: str,
    span: list[int],
    question: str,
    feedback: tuple[str, ...],
    read: Read,
    write: Write,
) -> str | None:
    start, end = span
    write(f"{sentence[:start]}[{sentence[start:end]}]{sentence[end:]}")
    write(question)
    while True:
        action = read(
            "Type a Persian meaning or enter :reveal after mental recall, :skip, or :quit: "
        ).strip()
        if not action.startswith(":") and normalize_fa(action):
            if normalize_fa(action) == normalize_fa(feedback[0]):
                write("Matches the provisional wording. Rate your recall separately.")
            else:
                write("Unassessed wording. Compare sense and negation with the explanation.")
            break
        if action in (":reveal", ":skip", ":quit"):
            break
    if action == ":quit":
        return None
    for line in feedback:
        write(line)
    if action == ":skip":
        return None
    while True:
        outcome = read("Self-assessment (recalled, partial, missed, :quit): ").strip()
        if outcome == ":quit":
            return None
        if outcome in _OUTCOMES:
            return outcome


def review_lesson(entry: ContextEntry, *, read: Read, write: Write) -> Iterator[tuple[str, str]]:
    """Yield each completed activity as it finishes, before the next prompt."""
    row = entry.lesson
    write("Private provisional lesson")
    write(f"Exam anchor {row['source_question_id']} ({row['source_span']['kind']})")
    if entry.repeated:
        write("This study and recall pair occurs in more than one unit.")
    write(row["study"])
    if read("Enter :study to show the proposed meaning and word parts: ").strip() != ":study":
        return
    morphology = row["morphology"]
    if morphology:
        answer = read(
            "Identify the base and affix (base + affix), Enter to pass or :quit: "
        ).strip()
        if answer == ":quit":
            return
        if answer:
            parts = [part.strip().casefold().strip("-") for part in answer.split("+")]
            expected = [morphology[k].casefold().strip("-") for k in ("base", "affix")]
            write(
                "Matches proposed components."
                if parts == expected
                else "Compare your analysis with the proposed components."
            )
    write(row["study_fa"])
    write(row["meaning_fa"])
    if morphology:
        form, base, affix = (morphology[key] for key in ("form", "base", "affix"))
        write(f"Proposed word formation for {form}. Base {base}, {morphology['position']} {affix}.")
        write(morphology["review_note"])
    recall = _review_activity(
        row["practice"],
        row["practice_span"],
        "Recall the meaning of the marked word in this sentence.",
        (row["meaning_fa"], row["practice_fa"]),
        read,
        write,
    )
    if recall is None:
        return
    yield "recall", recall
    probe = entry.transfer
    if (
        probe is not None
        and read("Enter :transfer to try a different word: ").strip() == ":transfer"
    ):
        result = _review_activity(
            probe["sentence"],
            probe["sentence_span"],
            "Infer the marked word's meaning from its parts and the sentence.",
            (probe["meaning_fa"], probe["translation_fa"], probe["explanation_fa"]),
            read,
            write,
        )
        if result is not None:
            yield "transfer", result


def _load_entries(args) -> tuple[ContextEntry, ...]:
    bank = _load(args.bank, args.bank_sha256)
    review = _load(args.followup, args.followup_sha256)
    transfer = None if args.transfer is None else _load(args.transfer, args.transfer_sha256)
    with (
        TemporaryDirectory(prefix="konkeroo-context-catalog-") as directory,
        closing(
            LearnerEventStore(
                args.content, args.content_sha256, Path(directory) / "catalog-check.db"
            )
        ) as store,
    ):
        return bind_context_catalog(
            bank,
            review,
            args.bank_sha256,
            snapshot=store.snapshot_sha256,
            units=store.adaptive_catalog(args.review_sha256, args.audit_sha256),
            transfer=transfer,
        )


def main(argv: list[str] | None = None, *, read: Read | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "bank", "followup"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--transfer", type=Path)
    parser.add_argument("--transfer-sha256")
    parser.add_argument("--review-sha256", required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--learner-id", required=True)
    storage = parser.add_mutually_exclusive_group(required=True)
    storage.add_argument("--evidence-db", type=Path)
    storage.add_argument("--learner-db", type=Path)
    parser.add_argument("--catalog", type=Path)
    parser.add_argument("--catalog-sha256")
    parser.add_argument(
        "--allow-migration", action="store_true", help="Back up and close older clients first."
    )
    parser.add_argument("--lesson", type=int, help="1-based catalog position")
    args = parser.parse_args(argv)
    if args.learner_db is not None:
        if args.catalog is None or not args.catalog_sha256:
            parser.error("--learner-db requires --catalog and --catalog-sha256")
    elif args.catalog is not None or args.catalog_sha256 is not None or args.allow_migration:
        parser.error("Shared catalog and migration options require --learner-db")
    if (args.transfer is None) != (args.transfer_sha256 is None):
        parser.error("Both transfer path and digest are required")
    try:
        _identifier(args.learner_id)
        entries = _load_entries(args)
        if args.lesson is not None and not 1 <= args.lesson <= len(entries):
            raise ValueError("Invalid lesson position")
        destination = args.learner_db or args.evidence_db
        if destination.is_symlink():
            raise ValueError("Expected direct database path")
        for path in (args.content, args.bank, args.followup, args.transfer, args.catalog):
            if path is not None and destination.exists() and destination.samefile(path):
                raise ValueError("Evidence and content inputs must be separate")
        backend = (
            _open_evidence(destination)
            if args.learner_db is None
            else EvidenceEventStore(
                args.content,
                args.content_sha256,
                destination,
                args.catalog,
                args.catalog_sha256,
                allow_migration=args.allow_migration,
            )
        )
        with closing(backend) as db:
            if args.lesson is not None:
                entry = entries[args.lesson - 1]
                for activity, outcome in review_lesson(
                    entry,
                    read=read or input,
                    write=tracked(
                        db,
                        args.learner_id,
                        print,
                        lambda: int(time.time()),
                        "context",
                        args.bank_sha256,
                    )
                    if isinstance(db, EvidenceEventStore)
                    else print,
                ):
                    probe = args.transfer_sha256 if activity == "transfer" else ""
                    now = int(time.time())
                    if isinstance(db, EvidenceEventStore):
                        db.record_context(
                            args.learner_id,
                            *entry.unit.key,
                            args.bank_sha256,
                            args.followup_sha256,
                            activity,
                            outcome,
                            now,
                            probe_sha256=probe,
                        )
                    else:
                        with db:
                            db.execute(
                                "INSERT INTO context_review VALUES (NULL,?,?,?,?,?,?,?,?,?,?)",
                                (
                                    args.learner_id,
                                    args.content_sha256,
                                    *entry.unit.key,
                                    args.bank_sha256,
                                    args.followup_sha256,
                                    probe,
                                    activity,
                                    outcome,
                                    now,
                                ),
                            )
                    print(f"Saved provisional {activity} self-assessment.")
            else:
                print("Select a provisional lesson with --lesson.")
                for index, entry in enumerate(entries, start=1):
                    transfer = " (transfer probe)" if entry.transfer is not None else ""
                    print(f"{index}. {entry.lesson['target']}{transfer}")
            if isinstance(db, EvidenceEventStore):
                counts = Counter(
                    (row.activity, row.outcome)
                    for row in db.contextual_history(args.learner_id)
                    if row.bank_sha256 == args.bank_sha256
                    and row.followup_sha256 == args.followup_sha256
                    and (row.activity == "recall" or row.probe_sha256 == args.transfer_sha256)
                )
                for (activity, outcome), count in sorted(counts.items()):
                    print(f"{activity} {outcome}: {count}")
                return 0
            for activity, outcome, count in db.execute(
                "SELECT activity, outcome, count(*) FROM context_review "
                "WHERE learner_id=? AND snapshot_sha256=? AND bank_sha256=? AND followup_sha256=? "
                "AND (activity='recall' OR probe_sha256=?) GROUP BY activity, outcome "
                "ORDER BY activity, outcome",
                (
                    args.learner_id,
                    args.content_sha256,
                    args.bank_sha256,
                    args.followup_sha256,
                    args.transfer_sha256,
                ),
            ):
                print(f"{activity} {outcome}: {count}")
    except (EOFError, KeyboardInterrupt):
        print("Review stopped. Completed self-assessments were saved.")
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(
            f"Context review failed ({type(exc).__name__}). Check inputs and storage.\n"
        )
        return 1
    return 0


def session_preview(entries, store, learner, read, write, clock):
    """Offer one opt-in preview after scheduled work. Never issue review events."""
    from english_exam.m4_context_catalog import RESOURCES

    pins = {k: v[1] for k, v in RESOURCES.items()}
    last = {
        (r.artifact_sha256, r.unit_id): r
        for r in store.contextual_history(learner)
        if r.activity == "recall"
        and r.bank_sha256 == pins["bank"]
        and r.followup_sha256 == pins["followup"]
    }

    def priority(entry):
        previous = last.get(entry.unit.key)
        return (
            previous is not None,
            0 if previous is None else previous.outcome == "recalled",
            0 if previous is None else previous.occurred_at,
            entry.unit.key,
        )

    if (
        not entries
        or read("Optional unscheduled context practice (:preview or Enter to finish): ").strip()
        != ":preview"
    ):
        return
    entry = min(entries, key=priority)
    write("Self-assessment only. No scheduling credit.")
    for activity, outcome in review_lesson(
        entry, read=read, write=tracked(store, learner, write, clock, "context", pins["bank"])
    ):
        store.record_context(
            learner,
            *entry.unit.key,
            pins["bank"],
            pins["followup"],
            activity,
            outcome,
            clock(),
            probe_sha256=pins["transfer"] if activity == "transfer" else "",
        )
        write(f"Saved {activity} self-report: {outcome}")


if __name__ == "__main__":
    raise SystemExit(main())
