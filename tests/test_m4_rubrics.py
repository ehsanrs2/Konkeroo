import hashlib
import json
import sqlite3
from dataclasses import replace

import pytest

from english_exam.m4_assessment import AnswerRubric, Choice, RetrievalSession
from english_exam.m4_events import LearnerEventStore
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_rubrics import CATALOG_VERSION, load_catalog

A = "a" * 64


def _sha(blob):
    return hashlib.sha256(blob).hexdigest()


@pytest.fixture
def catalog_files(tmp_path):
    content = tmp_path / "content.db"
    con = sqlite3.connect(content)
    with con:
        con.executescript(
            """
            CREATE TABLE learning_unit (
                artifact_sha256 TEXT, unit_id TEXT, unit_type TEXT, review_eligibility TEXT,
                prompt TEXT, knowledge_sha256 TEXT, concept_id TEXT
            );
            CREATE VIEW learning_unit_prompt AS SELECT * FROM learning_unit;
            CREATE TABLE learning_unit_feedback (
                artifact_sha256 TEXT, unit_id TEXT, expected_answer TEXT, feedback_fa TEXT,
                grading_guidance_fa TEXT
            );
            CREATE TABLE question_concept (artifact_sha256 TEXT, concept_id TEXT, question_id TEXT);
            """
        )
        for unit, kind, gate in (
            ("one", "MEANING_RECALL", "PRIVATE_PILOT_ONLY"),
            ("blocked", "MEANING_RECALL", "REVIEW_REQUIRED"),
            ("grammar", "GRAMMAR_APPLICATION", "PRIVATE_PILOT_ONLY"),
        ):
            con.execute(
                "INSERT INTO learning_unit VALUES (?, ?, ?, ?, 'Synthetic cue', 'k', 'c')",
                (A, unit, kind, gate),
            )
            con.execute(
                "INSERT INTO learning_unit_feedback VALUES (?, ?, 'answer', 'feedback', 'guide')",
                (A, unit),
            )
        con.execute("INSERT INTO question_concept VALUES ('k', 'c', 'synthetic-q')")
    con.close()
    rubric = AnswerRubric(
        A,
        "one",
        ("خوش‌قول",),
        ("بدقول", "خاموش", "بی‌نظم"),
        (
            Choice("a", "بدقول"),
            Choice("b", "خوش قول"),
            Choice("c", "خاموش"),
            Choice("d", "بی نظم"),
        ),
        "b",
    )
    digest = _sha(content.read_bytes())
    entry = {
        "artifact_sha256": A,
        "unit_id": "one",
        "prompt_sha256": _sha(b"Synthetic cue"),
        "source_question_ids": ["synthetic-q"],
        "review_note": "Synthetic provisional review",
        "accepted": list(rubric.accepted),
        "known_incorrect": list(rubric.known_incorrect),
        "choices": [{"choice_id": c.choice_id, "text": c.text} for c in rubric.choices],
        "correct_choice_id": "b",
        "rubric_sha256": rubric.sha256,
    }
    value = {
        "version": CATALOG_VERSION,
        "snapshot_sha256": digest,
        "review_status": "ASSISTANT_PROVISIONAL",
        "records": [entry],
    }
    return content, digest, tmp_path / "rubrics.json", value, rubric


def _load(files):
    content, digest, path, value, _ = files
    blob = json.dumps(value, ensure_ascii=False).encode()
    path.write_bytes(blob)
    return load_catalog(path, _sha(blob), content, digest)


def test_catalog_and_transient_evidence(catalog_files):
    content, digest, _, _, rubric = catalog_files
    catalog = _load(catalog_files)
    item = catalog.find(A, "one")
    assert item.rubric == rubric
    assert catalog.find(A, "missing") is None
    session = RetrievalSession(item.rubric)
    session.attempt("typed", "خوش قول")
    assert session.reveal()[1:] == ("matched", "not_shown")
    assert session.assess("hard").rubric_sha256 == rubric.sha256
    assert _sha(content.read_bytes()) == digest


@pytest.mark.parametrize("unit", ["blocked", "grammar", "missing"])
def test_gate_and_scope(catalog_files, unit):
    _, _, _, value, rubric = catalog_files
    value["records"][0]["unit_id"] = unit
    value["records"][0]["rubric_sha256"] = replace(rubric, unit_id=unit).sha256
    with pytest.raises(ValueError, match="gated or unsupported"):
        _load(catalog_files)


@pytest.mark.parametrize(
    ("field", "replacement", "error"),
    [
        ("prompt_sha256", "f" * 64, "Prompt digest mismatch"),
        ("source_question_ids", ["other"], "Source anchor mismatch"),
        ("rubric_sha256", "f" * 64, "Rubric digest mismatch"),
        ("review_note", "", "nonempty text"),
    ],
)
def test_invalid_record(catalog_files, field, replacement, error):
    catalog_files[3]["records"][0][field] = replacement
    with pytest.raises(ValueError, match=error):
        _load(catalog_files)


def test_duplicate_unit(catalog_files):
    records = catalog_files[3]["records"]
    records.append(records[0])
    with pytest.raises(ValueError, match="Duplicate unit rubric"):
        _load(catalog_files)


@pytest.mark.parametrize("field", ["version", "review_status", "snapshot_sha256"])
def test_policy_pin(catalog_files, field):
    catalog_files[3][field] = "unknown"
    with pytest.raises(ValueError):
        _load(catalog_files)


def test_digest_and_duplicate_json(catalog_files):
    content, digest, path, _, _ = catalog_files
    path.write_bytes(b'{"version":1,"version":2}')
    with pytest.raises(ValueError, match="File digest mismatch"):
        load_catalog(path, "f" * 64, content, digest)
    with pytest.raises(ValueError, match="Duplicate JSON key"):
        load_catalog(path, _sha(path.read_bytes()), content, digest)


def test_snapshot_bytes_and_sidecar(catalog_files):
    content, digest, path, _, _ = catalog_files
    catalog = _load(catalog_files)
    journal = content.with_name(content.name + "-wal")
    journal.touch()
    with pytest.raises(ValueError, match="checkpointed"):
        load_catalog(path, catalog.catalog_sha256, content, digest)
    journal.unlink()
    content.write_bytes(b"not the pinned snapshot")
    with pytest.raises(ValueError, match="File digest mismatch"):
        load_catalog(path, catalog.catalog_sha256, content, digest)


def _store_args(files):
    content, digest, path, _, _ = files
    catalog = _load(files)
    return content, digest, content.with_name("learner.db"), path, catalog.catalog_sha256


def _legacy(store, event_id, unit="grammar"):
    session = store.begin("local", event_id, A, unit)
    session.record_attempt()
    session.reveal()
    return session.complete("good", 100)


def _retrieval(store, event_id, response="خوش قول", learner="local"):
    session = store.begin_retrieval(learner, event_id, A, "one")
    session.attempt("typed", response)
    session.show_choices()
    session.choose("b")
    session.reveal()
    return session


def test_evidence_atomic_replay_and_privacy(catalog_files):
    args = _store_args(catalog_files)
    store = EvidenceEventStore(*args)
    try:
        session = _retrieval(store, "event", "unknown private response")
        recorded = session.complete("good", 100)
        assert recorded.evidence.typed_match == "unknown"
        assert recorded.evidence.choice_outcome == "correct"
        assert session.complete("good", 100) == recorded
        retry = _retrieval(store, "event", "unknown private response")
        assert retry.complete("good", 100) == recorded
        assert store.history("local") == (recorded.event,)
        assert store.evidence_history("local") == (recorded,)
        assert store.evidence_history("other") == ()
        with pytest.raises(ValueError, match="Conflicting event evidence"):
            _retrieval(store, "event").complete("good", 100)
        with pytest.raises(ValueError, match="Conflicting event evidence"):
            _legacy(store, "event", "one")
        _legacy(store, "legacy")
        assert len(store.history("local")) == 2
        assert store.evidence_history("local") == (recorded,)
    finally:
        store.close()
    assert b"unknown private response" not in args[2].read_bytes()
    reopened = EvidenceEventStore(*args)
    try:
        assert reopened.evidence_history("local") == (recorded,)
        assert len(reopened.history("local")) == 2
    finally:
        reopened.close()
    assert _sha(args[0].read_bytes()) == args[1]


def test_opt_in_migration_and_backup_restore(catalog_files):
    args = _store_args(catalog_files)
    original = LearnerEventStore(*args[:3])
    legacy = _legacy(original, "old", "one")
    original.close()
    backup = args[2].read_bytes()
    with pytest.raises(ValueError, match="Explicit migration required"):
        EvidenceEventStore(*args)
    assert args[2].read_bytes() == backup
    store = EvidenceEventStore(*args, allow_migration=True)
    try:
        assert store.history("local") == (legacy,)
        assert store.evidence_history("local") == ()
        with pytest.raises(ValueError, match="Conflicting event evidence"):
            _retrieval(store, "old").complete("good", 100)
        recorded = _retrieval(store, "new").complete("good", 101)
        assert recorded.event.sequence == legacy.sequence + 1
    finally:
        store.close()
    with pytest.raises(ValueError, match="Unrecognized learner database"):
        LearnerEventStore(*args[:3])
    restored = args[2].with_name("restored.db")
    restored.write_bytes(backup)
    old = LearnerEventStore(args[0], args[1], restored)
    try:
        assert old.history("local") == (legacy,)
    finally:
        old.close()


def test_atomic_child_failure_and_retry(catalog_files):
    args = _store_args(catalog_files)
    store = EvidenceEventStore(*args)
    try:
        session = _retrieval(store, "event")
        with store._db:
            store._db.execute(
                "CREATE TRIGGER reject_evidence AFTER INSERT ON retrieval_evidence "
                "BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END"
            )
        with pytest.raises(sqlite3.IntegrityError, match="synthetic failure"):
            session.complete("good", 100)
        assert store.history("local") == store.evidence_history("local") == ()
        with store._db:
            store._db.execute("DROP TRIGGER reject_evidence")
        recorded = session.complete("good", 100)
        assert store.history("local") == (recorded.event,)
        assert store.evidence_history("local") == (recorded,)
    finally:
        store.close()


def test_gate_and_incomplete_lifecycle(catalog_files):
    args = _store_args(catalog_files)
    store = EvidenceEventStore(*args)
    try:
        assert store.has_rubric(A, "one")
        assert not store.has_rubric(A, "grammar")
        with pytest.raises(ValueError, match="No pinned rubric"):
            store.begin_retrieval("local", "event", A, "grammar")
        with pytest.raises(ValueError, match="not eligible"):
            store.begin_retrieval("local", "event", A, "blocked")
        session = store.begin_retrieval("local", "event", A, "one")
        with pytest.raises(ValueError, match="Assessment requires"):
            session.complete("good", 100)
        session.attempt("mental")
        session.reveal()
        assert store.history("local") == ()
        assert session.complete("good", 100).evidence.typed_match is None
    finally:
        store.close()


def test_changed_catalog_conflicts_on_same_event(catalog_files):
    args = _store_args(catalog_files)
    store = EvidenceEventStore(*args)
    try:
        recorded = _retrieval(store, "event").complete("good", 100)
    finally:
        store.close()
    catalog_files[3]["records"][0]["review_note"] = "Changed review note"
    changed = _store_args(catalog_files)
    assert changed[-1] != args[-1]
    reopened = EvidenceEventStore(*changed)
    try:
        assert reopened.evidence_history("local") == (recorded,)
        with pytest.raises(ValueError, match="Conflicting event evidence"):
            _retrieval(reopened, "event").complete("good", 100)
    finally:
        reopened.close()


def test_bad_catalog_does_not_migrate(catalog_files):
    args = _store_args(catalog_files)
    old = LearnerEventStore(*args[:3])
    old.close()
    before = args[2].read_bytes()
    with pytest.raises(ValueError, match="File digest mismatch"):
        EvidenceEventStore(*args[:-1], "f" * 64, allow_migration=True)
    assert args[2].read_bytes() == before


def test_open_legacy_client_cannot_write_after_migration(catalog_files):
    args = _store_args(catalog_files)
    old = LearnerEventStore(*args[:3])
    store = EvidenceEventStore(*args, allow_migration=True)
    try:
        with pytest.raises(ValueError, match="schema changed"):
            _legacy(old, "event")
        assert store.history("local") == ()
    finally:
        old.close()
        store.close()


def test_backdated_evidence_leaves_no_child(catalog_files):
    store = EvidenceEventStore(*_store_args(catalog_files))
    try:
        first = _retrieval(store, "first").complete("good", 100)
        with pytest.raises(ValueError, match="Backdated event"):
            _retrieval(store, "second").complete("good", 99)
        assert store.evidence_history("local") == (first,)
        assert store.history("local") == (first.event,)
    finally:
        store.close()


def test_evidence_sql_constraints(catalog_files):
    store = EvidenceEventStore(*_store_args(catalog_files))
    try:
        _retrieval(store, "event").complete("good", 100)
        with pytest.raises(sqlite3.IntegrityError), store._db:
            store._db.execute("UPDATE retrieval_evidence SET typed_match=NULL")
        with pytest.raises(sqlite3.IntegrityError), store._db:
            store._db.execute("UPDATE retrieval_evidence SET event_id='missing'")
        assert store._db.execute("PRAGMA foreign_key_check").fetchall() == []
        assert store.evidence_history("local")[0].evidence.typed_match == "matched"
    finally:
        store.close()


def test_snapshot_isolation(catalog_files):
    args = _store_args(catalog_files)
    old = EvidenceEventStore(*args)
    try:
        recorded = _retrieval(old, "event").complete("good", 100)
    finally:
        old.close()
    changed = args[0].with_name("changed.db")
    changed.write_bytes(args[0].read_bytes())
    con = sqlite3.connect(changed)
    with con:
        con.execute("CREATE TABLE additional (value TEXT)")
    con.close()
    digest = _sha(changed.read_bytes())
    catalog_files[3]["snapshot_sha256"] = digest
    changed_files = (changed, digest, *catalog_files[2:])
    new = EvidenceEventStore(*_store_args(changed_files))
    try:
        assert new.history("local") == new.evidence_history("local") == ()
        with pytest.raises(ValueError, match="Conflicting event ID"):
            _retrieval(new, "event").complete("good", 100)
        assert new.evidence_history("local") == ()
    finally:
        new.close()
    # Restore the original catalog bytes before opening the original snapshot.
    catalog_files[3]["snapshot_sha256"] = args[1]
    reopened = EvidenceEventStore(*_store_args(catalog_files))
    try:
        assert reopened.evidence_history("local") == (recorded,)
    finally:
        reopened.close()
