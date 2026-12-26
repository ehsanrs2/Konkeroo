"""Opt-in atomic persistence of provisional retrieval evidence and ratings."""

from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

from english_exam import m4_events
from english_exam.m4_assessment import (
    Choice,
    ChoiceOutcome,
    Match,
    Mode,
    RetrievalEvidence,
    RetrievalSession,
)
from english_exam.m4_events import LearnerEvent, LearnerEventStore
from english_exam.m4_practice import Assessment, Feedback, PracticeSession, Prompt, Rating
from english_exam.m4_rubrics import load_catalog

_EVIDENCE_COLUMNS = (
    "version, catalog_sha256, rubric_sha256, attempt_mode, typed_match, choice_outcome"
)


@dataclass(frozen=True)
class RecordedEvidence:
    event: LearnerEvent
    catalog_sha256: str
    evidence: RetrievalEvidence


@dataclass(frozen=True)
class RetrievalFeedback:
    feedback: Feedback
    accepted: tuple[str, ...]
    typed_match: Match | None
    choice_outcome: ChoiceOutcome


class ContextRecord(NamedTuple):
    sequence: int
    learner_id: str
    snapshot_sha256: str
    artifact_sha256: str
    unit_id: str
    bank_sha256: str
    followup_sha256: str
    probe_sha256: str
    activity: str
    outcome: str
    occurred_at: int


_CONTEXT_COLUMNS = ", ".join(ContextRecord._fields)


class EvidenceEventStore(LearnerEventStore):
    """Private learner evidence store; back up and explicitly migrate old schemas."""

    _write_schema_version = 3

    def __init__(
        self,
        content_path: Path,
        expected_sha256: str,
        learner_path: Path,
        catalog_path: Path,
        catalog_sha256: str,
        *,
        allow_migration: bool = False,
    ):
        self._catalog = load_catalog(catalog_path, catalog_sha256, content_path, expected_sha256)
        self._allow_migration = allow_migration
        super().__init__(content_path, expected_sha256, learner_path)

    def _initialize(self) -> None:
        self._db.execute("PRAGMA foreign_keys=ON")
        app_id = self._db.execute("PRAGMA application_id").fetchone()[0]
        version = self._db.execute("PRAGMA user_version").fetchone()[0]
        fresh = (app_id, version) == (0, 0)
        if fresh:
            super()._initialize()
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            app_id = self._db.execute("PRAGMA application_id").fetchone()[0]
            version = self._db.execute("PRAGMA user_version").fetchone()[0]
            if app_id != m4_events._APPLICATION_ID or version not in (1, 2, 3):
                raise ValueError("Unrecognized learner database")
            self._db.execute(f"SELECT {m4_events._COLUMNS} FROM learner_event LIMIT 0")
            if version == 1:
                if not fresh and self._allow_migration is not True:
                    raise ValueError("Explicit migration required; back up learner database first")
                self._db.execute(
                    """
                    CREATE TABLE retrieval_evidence (
                        event_id TEXT PRIMARY KEY NOT NULL REFERENCES learner_event(event_id),
                        version TEXT NOT NULL CHECK(version='retrieval-v1'),
                        catalog_sha256 TEXT NOT NULL,
                        rubric_sha256 TEXT NOT NULL,
                        attempt_mode TEXT NOT NULL
                            CHECK(attempt_mode IN ('mental','typed','abstained')),
                        typed_match TEXT
                            CHECK(typed_match IN ('matched','known_incorrect','unknown')),
                        choice_outcome TEXT NOT NULL
                            CHECK(choice_outcome IN (
                                'not_shown','correct','incorrect','abstained'
                            )),
                        CHECK((attempt_mode='typed' AND typed_match IS NOT NULL)
                            OR (attempt_mode!='typed' AND typed_match IS NULL))
                    )
                    """
                )
                self._db.execute("PRAGMA user_version=2")
                version = 2
            if version == 2:
                if not fresh and self._allow_migration is not True:
                    raise ValueError("Explicit migration required; back up learner database first")
                self._db.execute(
                    """
                    CREATE TABLE contextual_evidence (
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
                        CHECK((activity='recall' AND probe_sha256='') OR
                              (activity='transfer' AND length(probe_sha256)=64))
                    )
                    """
                )
                self._db.execute(
                    "CREATE INDEX contextual_history ON contextual_evidence "
                    "(learner_id, snapshot_sha256, artifact_sha256, unit_id, occurred_at)"
                )
                self._db.execute("PRAGMA user_version=3")
            self._db.execute(f"SELECT {_EVIDENCE_COLUMNS} FROM retrieval_evidence LIMIT 0")
            self._db.execute(f"SELECT {_CONTEXT_COLUMNS} FROM contextual_evidence LIMIT 0")
            if self._db.execute("PRAGMA foreign_key_check").fetchone() is not None:
                raise ValueError("Invalid learner evidence references")

    def display_event(self, learner, kind, revision, example, tokens, at):
        m4_events._identifier(learner)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS display_v1(
            sequence INTEGER PRIMARY KEY,learner TEXT NOT NULL,snapshot TEXT NOT NULL,
            kind TEXT NOT NULL,revision TEXT NOT NULL,example TEXT NOT NULL,at INTEGER NOT NULL CHECK(at>=0))""")
            self._db.execute("""CREATE TABLE IF NOT EXISTS displayed_word_v1(
            learner TEXT NOT NULL,token TEXT NOT NULL,first_display INTEGER NOT NULL REFERENCES display_v1(sequence),
            PRIMARY KEY(learner,token))""")
            event = self._db.execute(
                "INSERT INTO display_v1(learner,snapshot,kind,revision,example,at) VALUES(?,?,?,?,?,?)",
                (learner, self.snapshot_sha256, kind, revision, example, at),
            )
            self._db.executemany(
                "INSERT OR IGNORE INTO displayed_word_v1 VALUES(?,?,?)",
                [(learner, t, event.lastrowid) for t in tokens],
            )

    def displayed_words(self, learner):
        m4_events._identifier(learner)
        if not self._db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='displayed_word_v1'"
        ).fetchone():
            return set()
        return {
            r[0]
            for r in self._db.execute(
                "SELECT token FROM displayed_word_v1 WHERE learner=?", (learner,)
            )
        }

    def phrase_history(self, learner):
        m4_events._identifier(learner)
        if not self._db.execute("SELECT 1 FROM sqlite_schema WHERE name='phrase_v1'").fetchone():
            return ()
        return tuple(
            self._db.execute(
                "SELECT revision,outcome,at FROM phrase_v1 WHERE learner=? AND snapshot=? ORDER BY sequence",
                (learner, self.snapshot_sha256),
            )
        )

    def save_phrase(self, learner, revision, outcome, at):
        m4_events._identifier(learner)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS phrase_v1(
            sequence INTEGER PRIMARY KEY, learner TEXT NOT NULL,snapshot TEXT NOT NULL,revision TEXT NOT NULL,
            outcome TEXT NOT NULL CHECK(outcome IN ('matched','unknown','unassessed')),at INTEGER NOT NULL CHECK(at>=0))""")
            self._db.execute(
                "INSERT INTO phrase_v1(learner,snapshot,revision,outcome,at) VALUES(?,?,?,?,?)",
                (learner, self.snapshot_sha256, revision, outcome, at),
            )

    def family_history(self, learner):
        m4_events._identifier(learner)
        if not self._db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='family_preview_v1'"
        ).fetchone():
            return ()
        return tuple(
            self._db.execute(
                """SELECT revision,kind,outcome,at FROM family_preview_v1
        WHERE learner=? AND (snapshot=? OR kind='exposure') ORDER BY sequence""",
                (learner, self.snapshot_sha256),
            )
        )

    def family_save(self, learner, rows, at):
        m4_events._identifier(learner)
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS family_preview_v1(
            sequence INTEGER PRIMARY KEY,learner TEXT NOT NULL,snapshot TEXT NOT NULL,
            revision TEXT NOT NULL,kind TEXT NOT NULL,outcome TEXT NOT NULL,at INTEGER NOT NULL CHECK(at>=0),
            CHECK((kind='exposure' AND outcome='shown') OR
            (kind IN ('form','affix') AND outcome IN ('matched','mismatch','unknown')) OR
            (kind='inference_self_report' AND outcome IN ('recalled','partial','missed','unknown'))))""")
            self._db.executemany(
                "INSERT INTO family_preview_v1(learner,snapshot,revision,kind,outcome,at) VALUES(?,?,?,?,?,?)",
                [
                    (learner, self.snapshot_sha256, rev, kind, outcome, at)
                    for rev, kind, outcome in rows
                ],
            )

    def context_attempts(self, learner_id):
        m4_events._identifier(learner_id)
        if not self._db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='reviewed_context_v1'"
        ).fetchone():
            return ()
        return tuple(
            self._db.execute(
                "SELECT revision,outcome,occurred_at FROM reviewed_context_v1 WHERE learner_id=? AND snapshot=? ORDER BY sequence",
                (learner_id, self.snapshot_sha256),
            )
        )

    def record_context_attempt(self, learner_id, revision, outcome, at):
        m4_events._identifier(learner_id)
        if (
            len(revision) != 64
            or outcome not in ("matched", "known_incorrect", "unknown", "abstained")
            or type(at) is not int
            or at < 0
        ):
            raise ValueError("Invalid contextual assessment")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS reviewed_context_v1(
            sequence INTEGER PRIMARY KEY, learner_id TEXT NOT NULL, snapshot TEXT NOT NULL,
            revision TEXT NOT NULL, outcome TEXT NOT NULL CHECK(outcome IN ('matched','known_incorrect','unknown','abstained')),
            occurred_at INTEGER NOT NULL CHECK(occurred_at>=0))""")
            self._db.execute(
                "INSERT INTO reviewed_context_v1(learner_id,snapshot,revision,outcome,occurred_at) VALUES(?,?,?,?,?)",
                (learner_id, self.snapshot_sha256, revision, outcome, at),
            )

    def exam_history(self, learner_id: str):
        m4_events._identifier(learner_id)
        if not self._db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='exam_recognition_v1'"
        ).fetchone():
            return ()
        return tuple(
            self._db.execute(
                "SELECT question_id,revision,outcome,occurred_at FROM exam_recognition_v1 WHERE learner_id=? AND snapshot=? ORDER BY sequence",
                (learner_id, self.snapshot_sha256),
            )
        )

    def record_exam(self, learner_id, question_id, revision, outcome, at):
        m4_events._identifier(learner_id)
        if (
            not question_id
            or len(revision) != 64
            or outcome not in ("key_match", "key_mismatch", "unknown")
            or type(at) is not int
            or at < 0
        ):
            raise ValueError("Invalid recognition evidence")
        with self._db:
            self._db.execute("BEGIN IMMEDIATE")
            self._db.execute("""CREATE TABLE IF NOT EXISTS exam_recognition_v1(
            sequence INTEGER PRIMARY KEY, learner_id TEXT NOT NULL, snapshot TEXT NOT NULL,
            question_id TEXT NOT NULL, revision TEXT NOT NULL,
            outcome TEXT NOT NULL CHECK(outcome IN ('key_match','key_mismatch','unknown')),
            occurred_at INTEGER NOT NULL CHECK(occurred_at>=0))""")
            self._db.execute(
                "INSERT INTO exam_recognition_v1(learner_id,snapshot,question_id,revision,outcome,occurred_at) VALUES(?,?,?,?,?,?)",
                (learner_id, self.snapshot_sha256, question_id, revision, outcome, at),
            )

    def record_context(
        self,
        learner_id: str,
        artifact_sha256: str,
        unit_id: str,
        bank_sha256: str,
        followup_sha256: str,
        activity: str,
        outcome: str,
        occurred_at: int,
        *,
        probe_sha256: str = "",
    ) -> None:
        """Append provisional context evidence without creating a scheduler event."""
        m4_events._identifier(learner_id)
        m4_events._identifier(unit_id)
        for digest in (artifact_sha256, bank_sha256, followup_sha256):
            m4_events._digest(digest)
        if probe_sha256 != "":
            m4_events._digest(probe_sha256)
        m4_events._timestamp(occurred_at)
        if activity not in ("recall", "transfer") or outcome not in (
            "recalled",
            "partial",
            "missed",
        ):
            raise ValueError("Invalid contextual activity or outcome")
        if (activity == "recall") != (probe_sha256 == ""):
            raise ValueError("Context probe pin does not match activity")
        if (artifact_sha256, unit_id) not in self.eligible_unit_revisions():
            raise ValueError("Context evidence references an ineligible unit")
        with self._db:
            self._db.execute(
                "INSERT INTO contextual_evidence "
                "(learner_id,snapshot_sha256,artifact_sha256,unit_id,bank_sha256,"
                "followup_sha256,probe_sha256,activity,outcome,occurred_at) "
                "VALUES (?,?,?,?,?,?,?,?,?,?)",
                (
                    learner_id,
                    self.snapshot_sha256,
                    artifact_sha256,
                    unit_id,
                    bank_sha256,
                    followup_sha256,
                    probe_sha256,
                    activity,
                    outcome,
                    occurred_at,
                ),
            )

    def contextual_history(self, learner_id: str) -> tuple[ContextRecord, ...]:
        """Committed provisional self-assessments for this learner and snapshot."""
        m4_events._identifier(learner_id)
        rows = self._db.execute(
            f"SELECT {_CONTEXT_COLUMNS} FROM contextual_evidence "
            "WHERE learner_id=? AND snapshot_sha256=? ORDER BY sequence",
            (learner_id, self.snapshot_sha256),
        )
        return tuple(ContextRecord(*row) for row in rows)

    @property
    def catalog_sha256(self) -> str:
        return self._catalog.catalog_sha256

    def has_rubric(self, artifact_sha256: str, unit_id: str) -> bool:
        return self._catalog.find(artifact_sha256, unit_id) is not None

    def has_choices(self, artifact_sha256: str, unit_id: str) -> bool:
        """Report availability without exposing any choice text or answer."""
        record = self._catalog.find(artifact_sha256, unit_id)
        return record is not None and bool(record.rubric.choices)

    def begin_retrieval(
        self, learner_id: str, event_id: str, artifact_sha256: str, unit_id: str
    ) -> "RecordedRetrievalSession":
        m4_events._identifier(learner_id)
        m4_events._identifier(event_id)
        m4_events._identifier(unit_id)
        m4_events._digest(artifact_sha256)
        practice = PracticeSession(self._content, artifact_sha256, unit_id)
        record = self._catalog.find(artifact_sha256, unit_id)
        if record is None:
            raise ValueError("No pinned rubric for unit")
        retrieval = RetrievalSession(record.rubric)
        return RecordedRetrievalSession(self, practice, retrieval, learner_id, event_id)

    def _evidence_row(self, event_id: str) -> tuple | None:
        return self._db.execute(
            f"SELECT {_EVIDENCE_COLUMNS} FROM retrieval_evidence WHERE event_id=?", (event_id,)
        ).fetchone()

    def _append(
        self, learner_id: str, event_id: str, assessment: Assessment, occurred_at: int
    ) -> LearnerEvent:
        def check_legacy(event: LearnerEvent, _existing: bool) -> None:
            if self._evidence_row(event.event_id) is not None:
                raise ValueError("Conflicting event evidence")

        return self._append_with_callback(
            learner_id, event_id, assessment, occurred_at, check_legacy
        )

    def _append_evidence(
        self, learner_id: str, event_id: str, evidence: RetrievalEvidence, occurred_at: int
    ) -> RecordedEvidence:
        record = self._catalog.find(evidence.artifact_sha256, evidence.unit_id)
        if record is None or record.rubric.sha256 != evidence.rubric_sha256:
            raise ValueError("Rubric revision mismatch")
        payload = (
            evidence.version,
            self._catalog.catalog_sha256,
            evidence.rubric_sha256,
            evidence.attempt_mode,
            evidence.typed_match,
            evidence.choice_outcome,
        )

        def persist(event: LearnerEvent, existing: bool) -> None:
            if existing:
                if self._evidence_row(event.event_id) != payload:
                    raise ValueError("Conflicting event evidence")
            else:
                self._db.execute(
                    f"INSERT INTO retrieval_evidence (event_id, {_EVIDENCE_COLUMNS}) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?)",
                    (event.event_id, *payload),
                )

        assessment = Assessment(evidence.artifact_sha256, evidence.unit_id, evidence.self_rating)
        event = self._append_with_callback(learner_id, event_id, assessment, occurred_at, persist)
        return RecordedEvidence(event, self._catalog.catalog_sha256, evidence)

    def evidence_history(self, learner_id: str) -> tuple[RecordedEvidence, ...]:
        """Committed evidence only; legacy events have no fabricated child row."""
        m4_events._identifier(learner_id)
        rows = self._db.execute(
            "SELECT e.sequence, e.event_id, e.learner_id, e.snapshot_sha256, e.artifact_sha256, "
            "e.unit_id, e.occurred_at, e.rating, r.version, r.catalog_sha256, r.rubric_sha256, "
            "r.attempt_mode, r.typed_match, r.choice_outcome FROM learner_event e "
            "JOIN retrieval_evidence r ON r.event_id=e.event_id "
            "WHERE e.learner_id=? AND e.snapshot_sha256=? ORDER BY e.sequence",
            (learner_id, self.snapshot_sha256),
        )
        result = []
        for row in rows:
            event = LearnerEvent(*row[:8])
            version, catalog, rubric, mode, match, choice = row[8:]
            evidence = RetrievalEvidence(
                version,
                event.artifact_sha256,
                event.unit_id,
                rubric,
                mode,
                match,
                choice,
                event.rating,
            )
            result.append(RecordedEvidence(event, catalog, evidence))
        return tuple(result)


class RecordedRetrievalSession:
    """Only a completed stepwise lifecycle can write an evidence-bearing event."""

    def __init__(
        self,
        store: EvidenceEventStore,
        practice: PracticeSession,
        retrieval: RetrievalSession,
        learner_id: str,
        event_id: str,
    ):
        self._store = store
        self._practice = practice
        self._retrieval = retrieval
        self._learner_id = learner_id
        self._event_id = event_id
        self._completion: tuple[RetrievalEvidence, int] | None = None

    @property
    def prompt(self) -> Prompt:
        return self._practice.prompt

    def attempt(self, mode: Mode, response: str | None = None) -> None:
        self._retrieval.attempt(mode, response)
        self._practice.record_attempt()

    def show_choices(self) -> tuple[Choice, ...]:
        return self._retrieval.show_choices()

    def choose(self, choice_id: str | None) -> None:
        self._retrieval.choose(choice_id)

    def reveal(self) -> RetrievalFeedback:
        accepted, match, choice = self._retrieval.reveal()
        return RetrievalFeedback(self._practice.reveal(), accepted, match, choice)

    def complete(self, rating: Rating, occurred_at: int) -> RecordedEvidence:
        m4_events._timestamp(occurred_at)
        if self._completion is None:
            evidence = self._retrieval.assess(rating)
            self._practice.assess(rating)
            self._completion = (evidence, occurred_at)
        evidence, timestamp = self._completion
        if (rating, occurred_at) != (evidence.self_rating, timestamp):
            raise ValueError("Completion already fixed")
        return self._store._append_evidence(self._learner_id, self._event_id, evidence, timestamp)
