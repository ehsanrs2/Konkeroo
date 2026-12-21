"""Private sentence-first review of provisional contextual lessons and transfer probes."""

import argparse
import os
import sqlite3
import sys
import time
from collections.abc import Callable, Iterator
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_context_bank import _load
from english_exam.m4_context_catalog import ContextEntry, bind_context_catalog
from english_exam.m4_events import LearnerEventStore, _identifier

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
        action = read("After mental recall, enter :reveal, :skip, or :quit: ").strip()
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
    write(row["study_fa"])
    write(row["meaning_fa"])
    morphology = row["morphology"]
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


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "bank", "followup"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--transfer", type=Path)
    parser.add_argument("--transfer-sha256")
    parser.add_argument("--review-sha256", required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--learner-id", required=True)
    parser.add_argument("--evidence-db", type=Path, required=True)
    parser.add_argument("--lesson", type=int, help="1-based catalog position")
    args = parser.parse_args(argv)
    if (args.transfer is None) != (args.transfer_sha256 is None):
        parser.error("Both transfer path and digest are required")
    try:
        _identifier(args.learner_id)
        entries = _load_entries(args)
        if args.lesson is not None and not 1 <= args.lesson <= len(entries):
            raise ValueError("Invalid lesson position")
        for path in (args.content, args.bank, args.followup, args.transfer):
            if path is not None and args.evidence_db.exists() and args.evidence_db.samefile(path):
                raise ValueError("Evidence and content inputs must be separate")
        with closing(_open_evidence(args.evidence_db)) as db:
            if args.lesson is not None:
                entry = entries[args.lesson - 1]
                for activity, outcome in review_lesson(entry, read=input, write=print):
                    with db:
                        db.execute(
                            "INSERT INTO context_review VALUES (NULL,?,?,?,?,?,?,?,?,?,?)",
                            (
                                args.learner_id,
                                args.content_sha256,
                                *entry.unit.key,
                                args.bank_sha256,
                                args.followup_sha256,
                                args.transfer_sha256 if activity == "transfer" else "",
                                activity,
                                outcome,
                                int(time.time()),
                            ),
                        )
                    print(f"Saved provisional {activity} self-assessment.")
            else:
                print("Select a provisional lesson with --lesson.")
                for index, entry in enumerate(entries, start=1):
                    transfer = " (transfer probe)" if entry.transfer is not None else ""
                    print(f"{index}. {entry.lesson['target']}{transfer}")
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


if __name__ == "__main__":
    raise SystemExit(main())
