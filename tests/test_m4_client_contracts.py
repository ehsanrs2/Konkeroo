import hashlib
import json
import sqlite3
from dataclasses import replace

import pytest

from english_exam.m4_assessment import AnswerRubric, Choice
from english_exam.m4_client_contracts import (
    CatalogAdapter,
    CatalogContract,
    ClientSession,
    RevisionContract,
    SessionContract,
    SessionRequest,
    StaleRevisionError,
)
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_pilot import SessionConfig
from english_exam.m4_pilot_v2 import run_session
from english_exam.m4_rubrics import CATALOG_VERSION

A = "a" * 64
K = "b" * 64
R = "c" * 64
C = "d" * 64


def _sha(blob):
    return hashlib.sha256(blob).hexdigest()


@pytest.fixture
def files(tmp_path):
    content = tmp_path / "content.db"
    con = sqlite3.connect(content)
    with con:
        con.executescript(
            """
            CREATE TABLE learning_unit (
                artifact_sha256 TEXT, unit_id TEXT, knowledge_sha256 TEXT,
                concept_id TEXT, unit_type TEXT, prompt TEXT, review_eligibility TEXT,
                PRIMARY KEY (artifact_sha256, unit_id)
            );
            CREATE VIEW learning_unit_prompt AS SELECT * FROM learning_unit;
            CREATE TABLE learning_unit_feedback (
                artifact_sha256 TEXT, unit_id TEXT, expected_answer TEXT, feedback_fa TEXT,
                grading_guidance_fa TEXT, caveats_json TEXT,
                PRIMARY KEY (artifact_sha256, unit_id)
            );
            CREATE TABLE question_concept (artifact_sha256 TEXT, concept_id TEXT, question_id TEXT);
            CREATE TABLE concept_cluster_member (
                audit_sha256 TEXT, cluster_id TEXT, knowledge_sha256 TEXT, concept_id TEXT
            );
            CREATE TABLE sense_review_mapping (
                review_sha256 TEXT, prior_audit_sha256 TEXT, prior_cluster_id TEXT, cluster_id TEXT
            );
            CREATE TABLE sense_review_cluster (
                review_sha256 TEXT, cluster_id TEXT, kind TEXT, source_anchored_question_count INT
            );
            """
        )
        for unit, count in (("a", 4), ("b", 3), ("c", 2), ("blocked", 10)):
            gate = "REVIEW_REQUIRED" if unit == "blocked" else "PRIVATE_PILOT_ONLY"
            unit_type = "CONTEXT_COMPLETION" if unit == "c" else "MEANING_RECALL"
            con.execute(
                "INSERT INTO learning_unit VALUES (?, ?, ?, ?, ?, ?, ?)",
                (A, unit, K, unit, unit_type, f"Synthetic cue {unit}", gate),
            )
            con.execute(
                "INSERT INTO learning_unit_feedback VALUES (?, ?, ?, ?, 'guide', ?)",
                (A, unit, "خوش‌قول", "خوش‌قول", json.dumps(["Synthetic caveat"])),
            )
            con.execute("INSERT INTO question_concept VALUES (?, ?, ?)", (K, unit, f"q-{unit}"))
            con.execute(
                "INSERT INTO sense_review_cluster VALUES (?, ?, 'vocabulary', ?)", (R, unit, count)
            )
            con.execute("INSERT INTO sense_review_mapping VALUES (?, ?, ?, ?)", (R, C, unit, unit))
            con.execute(
                "INSERT INTO concept_cluster_member VALUES (?, ?, ?, ?)", (C, unit, K, unit)
            )
    con.close()
    snapshot = _sha(content.read_bytes())
    rubric = AnswerRubric(
        A,
        "a",
        ("خوش‌قول",),
        ("بدقول", "خاموش", "بی‌نظم"),
        (
            Choice("x", "بدقول"),
            Choice("y", "خوش قول"),
            Choice("z", "خاموش"),
            Choice("w", "بی نظم"),
        ),
        "y",
    )
    entries = []
    for item in (rubric, replace(rubric, unit_id="b", choices=(), correct_choice_id=None)):
        entries.append(
            {
                "artifact_sha256": A,
                "unit_id": item.unit_id,
                "prompt_sha256": _sha(f"Synthetic cue {item.unit_id}".encode()),
                "source_question_ids": [f"q-{item.unit_id}"],
                "review_note": "Synthetic provisional rubric",
                "accepted": list(item.accepted),
                "known_incorrect": list(item.known_incorrect),
                "choices": [
                    {"choice_id": choice.choice_id, "text": choice.text} for choice in item.choices
                ],
                "correct_choice_id": item.correct_choice_id,
                "rubric_sha256": item.sha256,
            }
        )
    catalog = tmp_path / "catalog.json"
    catalog.write_text(
        json.dumps(
            {
                "version": CATALOG_VERSION,
                "snapshot_sha256": snapshot,
                "review_status": "ASSISTANT_PROVISIONAL",
                "records": entries,
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    return content, snapshot, tmp_path / "learner.db", catalog, _sha(catalog.read_bytes())


@pytest.fixture
def store(files):
    instance = EvidenceEventStore(*files)
    try:
        yield instance
    finally:
        instance.close()


def _request(files):
    _, snapshot, _, _, catalog_pin = files
    return SessionRequest(
        "local",
        RevisionContract(snapshot, catalog_pin, R, C),
        due_limit=0,
        new_limit=1,
    )


def test_contract_round_trip_is_deterministic_and_excludes_raw_response(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-1", 100)
    assert client.open_item("event-1") is not None
    client.attempt("typed", "private raw answer")
    state = client.contract()
    encoded = state.to_json()
    assert json.loads(encoded) == state.to_dict()
    assert "private raw answer" not in encoded
    assert SessionContract.from_dict(json.loads(encoded)) == state


def test_contract_lifecycle_choices_feedback_and_idempotent_submission(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-2", 100)
    client.open_item("event-2")
    client.attempt("typed", "unknown")
    choices = client.choices()
    assert [choice.choice_id for choice in choices] == ["x", "y", "z", "w"]
    client.choose("y")
    assert client.phase == "selected"
    feedback = client.reveal()
    assert feedback.typed_match == "unknown"
    assert feedback.choice_outcome == "correct"
    assert client.contract().feedback == feedback
    first = client.submit("good", 100)
    assert client.submit("good", 100) == first
    with pytest.raises(ValueError, match="Submission already fixed"):
        client.submit("again", 100)
    assert len(store.history("local")) == 1
    assert client.open_item("next-event") is None
    assert client.phase == "completed"


def test_contract_resume_discards_unsubmitted_attempt_and_reopens(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-3", 100)
    client.open_item("event-3")
    client.attempt("typed", "private raw answer")
    resumed = ClientSession.resume(store, request, client.contract().to_dict(), 101)
    assert resumed.phase == "ready"
    assert resumed.open_item("event-3") is not None
    resumed.attempt("mental")
    resumed.reveal()
    resumed.submit("easy", 101)
    assert [event.event_id for event in store.history("local")] == ["event-3"]


def test_contract_rejects_stale_content_and_catalog_revisions(files, store):
    request = _request(files)
    with pytest.raises(StaleRevisionError, match="Content snapshot revision mismatch"):
        ClientSession.start(
            store,
            replace(request, revision=replace(request.revision, content_sha256="f" * 64)),
            "s",
            100,
        )
    with pytest.raises(StaleRevisionError, match="Rubric catalog revision mismatch"):
        ClientSession.start(
            store,
            replace(request, revision=replace(request.revision, catalog_sha256="f" * 64)),
            "s",
            100,
        )


def test_contract_rejects_unknown_version(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-4", 100)
    state = client.contract().to_dict()
    state["version"] = "learning-client-contract-v0"
    with pytest.raises(ValueError, match="Unsupported client contract version"):
        SessionContract.from_dict(state)


def test_legacy_terminal_session_remains_available(files):
    content, snapshot, learner, catalog, catalog_pin = files
    output = []
    values = iter((":mental", ":reveal", "good"))
    store = EvidenceEventStore(content, snapshot, learner, catalog, catalog_pin)
    try:
        assert (
            run_session(
                store,
                SessionConfig("local", R, C, 0, 1),
                read=lambda _: next(values),
                write=output.append,
                clock=lambda: 100,
            )
            == 1
        )
    finally:
        store.close()


def test_catalog_adapter_exposes_pinned_metadata_without_answers(files, store):
    request = _request(files)
    adapter = CatalogAdapter(store, request.revision)
    contract = adapter.contract()
    assert CatalogContract.from_dict(json.loads(contract.to_json())) == contract
    assert contract.revision == request.revision
    assert contract.activity_types == ("CONTEXT_COMPLETION", "MEANING_RECALL")
    units = {(item.artifact_sha256, item.unit_id): item for item in contract.units}
    assert set(units) == {(A, "a"), (A, "b"), (A, "c")}
    assert units[(A, "a")].rubric_available and units[(A, "a")].choices_available
    assert units[(A, "b")].rubric_available and not units[(A, "b")].choices_available
    assert not units[(A, "c")].rubric_available and not units[(A, "c")].choices_available
    encoded = contract.to_json()
    assert "خوش‌قول" not in encoded
    assert "Synthetic cue" not in encoded


def test_catalog_adapter_rejects_stale_mapping_and_checks_session_request(files, store):
    request = _request(files)
    adapter = CatalogAdapter(store, request.revision)
    session = adapter.start_session(adapter.request("local"), "session-5", 100)
    assert session.phase == "ready"
    resumed = adapter.resume_session(adapter.request("local"), session.contract().to_dict(), 101)
    assert resumed.contract().revision == request.revision
    with pytest.raises(StaleRevisionError, match="Session revision mismatch"):
        adapter.start_session(
            replace(request, revision=replace(request.revision, review_sha256="f" * 64)),
            "session-6",
            100,
        )
    with pytest.raises(StaleRevisionError, match="Curriculum mapping revision mismatch"):
        CatalogAdapter(store, replace(request.revision, audit_sha256="f" * 64))


def test_evidence_changes_next_eligible_session_and_abort_is_terminal(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-7", 100)
    client.open_item("event-7")
    client.attempt("abstained")
    feedback = client.reveal()
    assert feedback.typed_match is None
    client.submit("again", 100)
    next_request = replace(request, due_limit=1, new_limit=0)
    before_due = ClientSession.start(store, next_request, "session-8", 699)
    assert before_due.contract().planned == ()
    after_due = ClientSession.start(store, next_request, "session-9", 700)
    assert [
        (item.artifact_sha256, item.unit_id, item.category) for item in after_due.contract().planned
    ] == [(A, "a", "review")]
    after_due.abort()
    assert after_due.phase == "aborted"
    with pytest.raises(ValueError, match="Session is aborted"):
        after_due.open_item("event-9")


def test_pipeline_client_contract_check_runs_on_synthetic_store(files, store):
    from english_exam.m4_core_pipeline import _check_client_contract

    request = _request(files)
    result = _check_client_contract(store, request.revision)
    assert result["units"] == 3
    assert result["activity_types"] == ["CONTEXT_COMPLETION", "MEANING_RECALL"]
    assert result["rubric_units"] == 2 and result["choice_units"] == 1
    assert result["session_transitions"] is True
    assert result["interruption_recovery"] is True
    assert result["stale_revision_rejected"] is True
    assert result["legacy_flow_checked"] is True


def test_contract_matched_attempt_and_incorrect_choice_are_separate(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-10", 100)
    client.open_item("event-10")
    client.attempt("typed", "خوش قول")
    choices = client.choices()
    client.choose(choices[0].choice_id)
    feedback = client.reveal()
    assert feedback.typed_match == "matched"
    assert feedback.choice_outcome == "incorrect"
    assessment = client.submit("hard", 100)
    assert assessment.attempt_mode == "typed"
    assert assessment.typed_match == "matched"
    assert assessment.choice_outcome == "incorrect"


def test_contract_interruption_after_reveal_discards_unsubmitted_feedback(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-11", 100)
    client.open_item("event-11")
    client.attempt("mental")
    client.reveal()
    assert client.phase == "revealed"
    resumed = ClientSession.resume(store, request, client.contract().to_dict(), 101)
    assert resumed.phase == "ready"
    assert store.history("local") == ()
    assert resumed.open_item("event-11") is not None
    assert resumed.phase == "presented"


def test_contract_abstained_choice_and_duplicate_open_rejection(files, store):
    request = _request(files)
    client = ClientSession.start(store, request, "session-12", 100)
    client.open_item("event-12")
    client.attempt("abstained")
    with pytest.raises(ValueError, match="An item is already open"):
        client.open_item("other-event")
    client.choices()
    client.choose(None)
    feedback = client.reveal()
    assert feedback.choice_outcome == "abstained"
