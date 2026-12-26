import hashlib
import json
import sqlite3
from dataclasses import replace
from datetime import UTC, datetime

import pytest

from english_exam.m4_assessment import AnswerRubric, Choice
from english_exam.m4_events import LearnerEventStore
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_pilot import SessionConfig
from english_exam.m4_pilot_v2 import _queue, main, run_session
from english_exam.m4_rubrics import CATALOG_VERSION
from english_exam.m4_scheduler import replay_state

A = "a" * 64
K = "b" * 64
R = "c" * 64
C = "d" * 64
CONFIG = SessionConfig("local", R, C, 20, 3)


def _sha(blob):
    return hashlib.sha256(blob).hexdigest()


@pytest.fixture
def files(tmp_path):
    content = tmp_path / "content.db"
    con = sqlite3.connect(content)
    with con:
        con.executescript("""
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
            """)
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


def _run(
    store,
    answers,
    *,
    config=CONFIG,
    now=100,
    priority_features=None,
    priority_exam_evidence=None,
    interleave_activity_types=False,
):
    outputs = []
    inputs = iter(answers)

    def read(_prompt):
        answer = next(inputs, ":quit")
        if isinstance(answer, BaseException):
            raise answer
        return answer

    completed = run_session(
        store,
        config,
        read=read,
        write=outputs.append,
        clock=lambda: now,
        priority_features=priority_features,
        priority_exam_evidence=priority_exam_evidence,
        interleave_activity_types=interleave_activity_types,
    )
    return completed, outputs


def test_unknown_assisted_legacy_and_resume(files):
    store = EvidenceEventStore(*files)
    try:
        count, output = _run(
            store,
            [
                "private response",
                ":choices",
                "5",
                "2",
                "a",
                ":mental",
                ":reveal",
                "h",
                ":skip",
                "g",
            ],
        )
        assert count == 3
        assert [event.unit_id for event in store.history("local")] == ["a", "b", "c"]
        assert [event.rating for event in store.history("local")] == ["again", "hard", "good"]
        first, second = [record.evidence for record in store.evidence_history("local")]
        assert (first.attempt_mode, first.typed_match, first.choice_outcome) == (
            "typed",
            "unknown",
            "correct",
        )
        assert (second.attempt_mode, second.typed_match, second.choice_outcome) == (
            "mental",
            None,
            "not_shown",
        )
        assert any("Unknown; not necessarily incorrect" in line for line in output)
        assert any("No rubric" in line for line in output)
        assert "Evidence-bearing events: 2 | Self-ratings without evidence: 1" in output
        assert "Typed answer: matched=0, known_incorrect=0, unknown=1" in output
        assert "Choices: correct=1, incorrect=0, abstained=0, not_shown=1" in output
        assert output.count("Provisional answer: خوش‌قول") == 3
        assert output.count("Caveat: Synthetic caveat") == 3
        assert not any(line.startswith("Explanation:") for line in output)
        assert not any(
            "private response" in line or "Synthetic cue blocked" in line for line in output
        )
        assert store.evidence_history("other") == ()
        assert store.history("other") == ()
    finally:
        store.close()
    assert b"private response" not in files[2].read_bytes()
    reopened = EvidenceEventStore(*files)
    try:
        count, output = _run(
            reopened,
            ["خوش قول", ":reveal", "easy"],
            now=700,
            config=replace(CONFIG, new_limit=0),
        )
        assert count == 1
        assert "[1/1] Review" in output
        assert reopened.evidence_history("local")[-1].evidence.typed_match == "matched"
        assert replay_state(reopened, "local")[0].due_at == 700 + 4 * 86400
    finally:
        reopened.close()
    assert _sha(files[0].read_bytes()) == files[1]
    assert _sha(files[3].read_bytes()) == files[4]


def test_v2_interleaves_new_activity_types_and_compatibility_is_selectable(store):
    config = replace(CONFIG, due_limit=0, new_limit=2)
    assert [item.unit_id for item in _queue(store, config, 100).new] == ["a", "c"]
    assert [
        item.unit_id for item in _queue(store, config, 100, interleave_activity_types=False).new
    ] == ["a", "b"]


def test_contextual_evidence_is_separate_from_scheduler_history(files):
    store = EvidenceEventStore(*files)
    store.record_context("local", A, "a", "e" * 64, "f" * 64, "recall", "partial", 100)
    store.record_context(
        "local", A, "a", "e" * 64, "f" * 64, "transfer", "recalled", 101, probe_sha256="1" * 64
    )
    assert store.history("local") == ()
    assert [row[8:10] for row in store.contextual_history("local")] == [
        ("recall", "partial"),
        ("transfer", "recalled"),
    ]
    store.close()
    reopened = EvidenceEventStore(*files)
    try:
        assert len(reopened.contextual_history("local")) == 2
        assert reopened.history("local") == ()
    finally:
        reopened.close()


def test_no_leakage_before_attempt_selection_and_feedback(store):
    outputs = []
    inputs = iter([":choices", "...", "خوش قول", ":choices", "9", "2", "e"])
    seen = []

    def read(_prompt):
        answer = next(inputs)
        seen.append(answer)
        if len(seen) <= 4:
            assert not any("بدقول" in line or "Provisional answer" in line for line in outputs)
        if len(seen) in (5, 6):
            assert "1. بدقول" in outputs
            assert not any("Provisional answer" in line or "Matches" in line for line in outputs)
        if len(seen) == 7:
            assert "Provisional answer: خوش‌قول" in outputs
        assert store.history("local") == ()
        return answer

    assert (
        run_session(
            store, replace(CONFIG, new_limit=1), read=read, write=outputs.append, clock=lambda: 100
        )
        == 1
    )
    result = store.evidence_history("local")[0].evidence
    assert result.typed_match == "matched"
    assert result.choice_outcome == "correct"
    assert result.self_rating == "easy"


@pytest.mark.parametrize(
    ("answers", "mode", "match", "choice"),
    [
        (["بدقول", ":choices", "1", "again"], "typed", "known_incorrect", "incorrect"),
        ([":skip", ":choices", ":skip", "hard"], "abstained", None, "abstained"),
        ([":mental", ":reveal", "good"], "mental", None, "not_shown"),
        (["q", ":reveal", "easy"], "typed", "unknown", "not_shown"),
        (["::quit", ":reveal", "a"], "typed", "unknown", "not_shown"),
    ],
)
def test_modes(store, answers, mode, match, choice):
    count, _ = _run(store, answers, config=replace(CONFIG, new_limit=1))
    assert count == 1
    result = store.evidence_history("local")[0].evidence
    assert (result.attempt_mode, result.typed_match, result.choice_outcome) == (mode, match, choice)


@pytest.mark.parametrize("stop", [":quit", EOFError(), KeyboardInterrupt()])
@pytest.mark.parametrize(
    "prefix", [[], [":mental"], [":mental", ":choices"], [":mental", ":reveal"]]
)
def test_interruption_never_commits_partial_event(store, stop, prefix):
    count, output = _run(store, [*prefix, stop], config=replace(CONFIG, new_limit=1))
    assert count == 0
    assert store.history("local") == store.evidence_history("local") == ()
    assert "Completed session ratings: 0/1" in output


def test_optional_choices_unavailable(store):
    _run(store, [":mental", ":reveal", "g"], config=replace(CONFIG, new_limit=1))
    count, output = _run(
        store, ["خوش قول", ":choices", ":reveal", "g"], config=replace(CONFIG, new_limit=1)
    )
    assert count == 1
    assert not any(line.startswith("1. ") for line in output)
    assert store.evidence_history("local")[-1].evidence.choice_outcome == "not_shown"


def test_due_backlog_and_zero_limits(store):
    _run(
        store,
        [":mental", ":reveal", "a", ":mental", ":reveal", "a"],
        config=replace(CONFIG, new_limit=2),
    )
    count, output = _run(
        store, [":mental", ":reveal", "g"], config=replace(CONFIG, due_limit=1), now=700
    )
    assert count == 1
    assert "Session: 1 review and 0 new. Exit: :quit" in output
    assert [event.unit_id for event in store.history("local")] == ["a", "b", "a"]
    count, output = _run(store, [], config=replace(CONFIG, due_limit=0, new_limit=0), now=700)
    assert count == 0
    assert "Completed session ratings: 0/0" in output
    assert "Evidence-bearing events: 3 | Self-ratings without evidence: 0" in output


def test_local_due_display_and_utc_persistence(store):
    count, output = _run(store, [":mental", ":reveal", "a"], config=replace(CONFIG, new_limit=1))
    assert count == 1
    local = datetime.fromtimestamp(700, tz=UTC).astimezone().isoformat()
    assert f"Saved. Next review (Local time: {local})" in output
    assert store.history("local")[0].occurred_at == 100


def _args(files):
    return [
        "--content",
        str(files[0]),
        "--content-sha256",
        files[1],
        "--learner-db",
        str(files[2]),
        "--learner-id",
        "local",
        "--review-sha256",
        R,
        "--audit-sha256",
        C,
        "--catalog",
        str(files[3]),
        "--catalog-sha256",
        files[4],
        "--due-limit",
        "0",
        "--new-limit",
        "0",
    ]


def test_cli_requires_catalog_and_pin(files):
    args = _args(files)
    for flag in ("--catalog", "--catalog-sha256"):
        index = args.index(flag)
        with pytest.raises(SystemExit) as exc:
            main(args[:index] + args[index + 2 :])
        assert exc.value.code == 2
    assert not files[2].exists()


def test_cli_migration_opt_in_and_bad_catalog(files, capsys):
    legacy = LearnerEventStore(*files[:3])
    try:
        session = legacy.begin("local", "event", A, "a")
        session.record_attempt()
        session.reveal()
        first = session.complete("good", 100)
    finally:
        legacy.close()
    backup = files[2].read_bytes()
    args = _args(files)
    assert main(args) == 1
    assert files[2].read_bytes() == backup
    bad = args.copy()
    bad[bad.index("--catalog-sha256") + 1] = "f" * 64
    assert main([*bad, "--allow-migration"]) == 1
    assert files[2].read_bytes() == backup
    bad = args.copy()
    bad[bad.index("--review-sha256") + 1] = "f" * 64
    assert main([*bad, "--allow-migration"]) == 1
    assert files[2].read_bytes() == backup
    assert main([*args, "--allow-migration"]) == 0
    assert main(args) == 0
    assert "Self-ratings without evidence: 1" in capsys.readouterr().out
    reopened = EvidenceEventStore(*files)
    try:
        assert reopened.history("local") == (first,)
        assert reopened.evidence_history("local") == ()
    finally:
        reopened.close()
    with pytest.raises(ValueError, match="Unrecognized learner database"):
        LearnerEventStore(*files[:3])


def test_write_failure_does_not_downgrade(store):
    with store._db:
        store._db.execute(
            "CREATE TRIGGER reject_evidence AFTER INSERT ON retrieval_evidence "
            "BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END"
        )
    with pytest.raises(sqlite3.IntegrityError, match="synthetic failure"):
        _run(store, [":mental", ":reveal", "g"], config=replace(CONFIG, new_limit=1))
    assert store.history("local") == store.evidence_history("local") == ()


@pytest.mark.parametrize("stop", [":quit", EOFError(), KeyboardInterrupt()])
def test_legacy_quit_after_feedback(store, stop):
    _run(
        store,
        [":mental", ":reveal", "g", ":mental", ":reveal", "g"],
        config=replace(CONFIG, new_limit=2),
    )
    before = store.history("local")
    count, output = _run(store, [":mental", stop], config=replace(CONFIG, new_limit=1))
    assert count == 0
    assert "Provisional answer: خوش‌قول" in output
    assert store.history("local") == before
    assert len(store.evidence_history("local")) == 2


def test_invalid_cli_limit_and_path_alias(files):
    args = _args(files)
    args[args.index("--new-limit") + 1] = "-1"
    with pytest.raises(SystemExit) as exc:
        main(args)
    assert exc.value.code == 2
    assert not files[2].exists()
    args = _args(files)
    args[args.index("--learner-db") + 1] = str(files[3])
    assert main(args) == 1
    assert _sha(files[3].read_bytes()) == files[4]


def test_delayed_recall_uses_last_review_and_initial_response(store):
    config = replace(CONFIG, new_limit=1)
    for now, answer, expected in (
        (100, "بدقول", (0, 0, 0)),
        (86499, "خوش قول", (0, 0, 0)),
        (172899, "بدقول", (0, 1, 0)),
        (259299, "unlisted", (0, 1, 1)),
        (345699, "خوش قول", (1, 1, 1)),
    ):
        count, output = _run(store, [answer, ":reveal", "again"], config=config, now=now)
        assert count == 1
        matched, incorrect, unknown = expected
        assert (
            f"Repeat reviews after at least 24h | Typed matches: {matched}, "
            f"known incorrect: {incorrect}, unknown: {unknown}, without typed assessment: 0"
        ) in output


def test_new_unit_explains_pinned_priority_evidence(store):
    feature = {("a" * 64, "a"): {"count": 9, "year_counts": {"1395": 3, "1400": 6}}}
    count, output = _run(
        store,
        ["خوش قول", ":reveal", "good"],
        config=replace(CONFIG, due_limit=0, new_limit=1),
        priority_features=feature,
    )
    assert count == 1
    assert any("9 occurrences across 2 exam years" in line for line in output)


def test_new_unit_explains_linked_exam_question_without_revealing_source_text(store):
    profile = {
        ("a" * 64, "a"): {
            "source_question_count": 2,
            "year_counts": {"1395": 1, "1400": 1},
            "section_counts": {"reading": 1, "vocabulary": 1},
            "source_questions": [
                {
                    "question_id": "1395-510A-Q03",
                    "year": 1395,
                    "section": "vocabulary",
                    "question_review_status": "OWNER_CONFIRMED_TRANSCRIPTION",
                },
                {
                    "question_id": "1400-510A-Q18",
                    "year": 1400,
                    "section": "reading",
                    "question_review_status": "PENDING_OWNER_REVIEW",
                },
            ],
        }
    }
    count, output = _run(
        store,
        ["خوش قول", ":reveal", "good"],
        config=replace(CONFIG, due_limit=0, new_limit=1),
        priority_exam_evidence=profile,
    )
    assert count == 1
    reason = next(line for line in output if line.startswith("Source-linked exam questions:"))
    assert "2 across 2 years" in reason
    assert "reading 1, vocabulary 1" in reason
    assert "1395-510A-Q03" in reason and "1400-510A-Q18" in reason
    assert any("1 linked question records remain pending review" in line for line in output)
    assert "source excerpt" not in reason.lower()


def test_v2_context_migration_requires_permission_and_preserves_history(files):
    store = EvidenceEventStore(*files)
    session = store.begin("local", "prior-review", A, "a")
    session.record_attempt()
    session.reveal()
    session.complete("good", 100)
    prior = store.history("local")
    store.close()
    # Recreate the historical V2 schema on a disposable fixture database.
    with sqlite3.connect(files[2]) as db:
        db.execute("DROP TABLE contextual_evidence")
        db.execute("PRAGMA user_version=2")
    before = files[2].read_bytes()
    with pytest.raises(ValueError, match="Explicit migration required"):
        EvidenceEventStore(*files)
    assert files[2].read_bytes() == before
    migrated = EvidenceEventStore(*files, allow_migration=True)
    try:
        assert migrated.history("local") == prior
        assert migrated.contextual_history("local") == ()
        migrated.record_context("local", A, "a", "e" * 64, "f" * 64, "recall", "partial", 101)
        assert migrated.history("local") == prior
        assert migrated.contextual_history("other") == ()
    finally:
        migrated.close()


def test_shared_context_cli_preserves_queue_and_reports_in_pilot(files, monkeypatch, capsys):
    from english_exam import m4_context_pilot as pilot
    from english_exam.m4_context_catalog import ContextEntry

    store = EvidenceEventStore(*files)
    try:
        before = _queue(store, CONFIG, 100)
    finally:
        store.close()
    entry = ContextEntry(before.new[0], {"target": "example"}, {}, False, {"id": "probe"})
    monkeypatch.setattr(pilot, "_load_entries", lambda args: (entry,))
    monkeypatch.setattr(
        pilot,
        "review_lesson",
        lambda *a, **kw: iter([("recall", "partial"), ("transfer", "missed")]),
    )
    content, snapshot, learner, catalog, pin = files
    monkeypatch.chdir(content.parent)
    for name in ("bank", "followup", "probe"):
        (content.parent / name).touch()
    args = [
        "--content",
        str(content),
        "--content-sha256",
        snapshot,
        "--learner-db",
        str(learner),
        "--catalog",
        str(catalog),
        "--catalog-sha256",
        pin,
        "--learner-id",
        "local",
        "--review-sha256",
        R,
        "--audit-sha256",
        C,
        "--bank",
        "bank",
        "--bank-sha256",
        A,
        "--followup",
        "followup",
        "--followup-sha256",
        K,
        "--transfer",
        "probe",
        "--transfer-sha256",
        R,
    ]
    assert pilot.main([*args, "--lesson", "1"]) == 0
    capsys.readouterr()
    assert pilot.main(args[:-4]) == 0
    output = capsys.readouterr().out
    assert "recall partial: 1" in output and "transfer missed" not in output
    store = EvidenceEventStore(*files)
    try:
        assert _queue(store, CONFIG, 100) == before
        _, lines = _run(store, [":quit"])
        assert any("transfer missed: 1" in line for line in lines)
    finally:
        store.close()


def test_migration_rolls_back_after_index_collision(files):
    store = EvidenceEventStore(*files)
    _run(store, [":mental", ":reveal", "good"], config=replace(CONFIG, new_limit=1))
    prior = store.evidence_history("local")
    store.close()
    with sqlite3.connect(files[2]) as db:
        db.execute("DROP TABLE contextual_evidence")
        db.execute("CREATE INDEX contextual_history ON learner_event(unit_id)")
        db.execute("PRAGMA user_version=2")
    with pytest.raises(sqlite3.OperationalError, match="already exists"):
        EvidenceEventStore(*files, allow_migration=True)
    with sqlite3.connect(files[2]) as db:
        assert db.execute("PRAGMA user_version").fetchone() == (2,)
        assert not db.execute(
            "SELECT 1 FROM sqlite_schema WHERE name='contextual_evidence'"
        ).fetchall()
        db.execute("DROP INDEX contextual_history")
    migrated = EvidenceEventStore(*files, allow_migration=True)
    try:
        assert migrated.evidence_history("local") == prior and len(prior) == 1
    finally:
        migrated.close()


def test_curriculum_rejects_promoted_or_stale_units(store):
    from dataclasses import asdict

    from english_exam.m4_unit_exam_evidence import curriculum_features

    units = store.adaptive_catalog(R, C)
    profile = {
        "catalog_version": "private-curriculum-v1",
        "rubric_sha256": store.catalog_sha256,
        "units": [
            {
                "artifact_sha256": u.artifact_sha256,
                "unit_id": u.unit_id,
                "curriculum": {
                    **asdict(u),
                    "status": "unlinked",
                    "eligibility": "PRIVATE_PILOT_ONLY",
                    "assessment": "provisional_rubric"
                    if store.has_rubric(*u.key)
                    else "self_rating",
                },
            }
            for u in units
        ],
    }
    assert curriculum_features(profile, units, store) == {}
    for field in ("prompt_sha256", "eligibility", "assessment"):
        row = profile["units"][0]["curriculum"]
        original = row[field]
        row[field] = "invalid"
        with pytest.raises(ValueError, match="unit mismatch"):
            curriculum_features(profile, units, store)
        row[field] = original


def test_shared_history_isolated_by_snapshot_even_with_identical_unit_ids(files):
    from contextlib import closing

    content, _, learner, catalog, _ = files
    with closing(EvidenceEventStore(*files)) as first:
        _run(first, [":mental", ":reveal", "good"], config=replace(CONFIG, new_limit=1))
        first.record_context("local", A, "a", "e" * 64, "f" * 64, "recall", "partial", 100)
        prior = first.evidence_history("local")
        assert len(prior) == 1
    revised = content.with_name("second.db")
    revised.write_bytes(content.read_bytes())
    with closing(sqlite3.connect(revised)) as db:
        db.execute("CREATE TABLE fixture_revision(number INTEGER)")
    snapshot = _sha(revised.read_bytes())
    updated = catalog.with_name("second.json")
    data = json.loads(catalog.read_bytes())
    data["snapshot_sha256"] = snapshot
    updated.write_text(json.dumps(data), encoding="utf-8")
    with closing(
        EvidenceEventStore(revised, snapshot, learner, updated, _sha(updated.read_bytes()))
    ) as second:
        assert second.history("local") == second.evidence_history("local") == ()
        assert second.contextual_history("local") == ()
        second.record_context("local", A, "a", "e" * 64, "f" * 64, "recall", "recalled", 101)
    with closing(EvidenceEventStore(*files)) as original:
        assert original.evidence_history("local") == prior
        assert [row.outcome for row in original.contextual_history("local")] == ["partial"]


def test_exam_recognition_reopens_without_creating_review_events(files):
    from contextlib import closing

    from english_exam.m4_exam_activity import ExamActivity

    activity = ExamActivity(
        "qid", "reading", "passage", "question", ("one", "two"), 2, "explanation", "a" * 64
    )
    config = replace(CONFIG, new_limit=0)

    def attempt(store, reply, at):
        answers = iter(["reading", reply])
        output = []

        def read(prompt):
            assert "explanation" not in output
            return next(answers)

        run_session(
            store, config, read=read, write=output.append, clock=lambda: at, exams=(activity,)
        )
        return output

    with closing(EvidenceEventStore(*files)) as store:
        assert "explanation" not in attempt(store, ":quit", 1)
        assert not store.exam_history("local")
        assert "explanation" in attempt(store, "1", 2)
    with closing(EvidenceEventStore(*files)) as store:
        assert not store.exam_history("someone-else")
        assert "question" not in attempt(store, "2", 3)
        attempt(store, ":skip", 86402)
        attempt(store, "2", 172802)
        assert [r[2] for r in store.exam_history("local")] == [
            "key_mismatch",
            "unknown",
            "key_match",
        ]
        assert store.history("local") == store.contextual_history("local") == ()
        assert replay_state(store, "local") == ()


def test_owner_decisions_and_delayed_context_are_revision_specific(store):
    from english_exam import m4_reviewed_context as reviewed
    from english_exam.m4_context_catalog import RESOURCES, ContextEntry

    unit = next(u for u in store.adaptive_catalog(R, C) if u.unit_id == "a")
    entry = ContextEntry(
        unit,
        {
            "study": "Study example",
            "study_fa": "study translation",
            "meaning_fa": "meaning",
            "practice": "A task",
            "practice_span": [2, 6],
            "practice_fa": "practice translation",
        },
        {},
        False,
        None,
    )
    rubric = AnswerRubric(*unit.key, ("یک کار", "وظیفه"), ("بدون کار",))
    decision = {
        "artifact_sha256": unit.key[0],
        "unit_id": unit.key[1],
        "role": "owner",
        "reviewer": "synthetic fixture",
        "rationale": "test only",
        "reviewed_at": "2026-01-01",
        "decision": "allow_private",
        "accepted": rubric.accepted,
        "known_incorrect": rubric.known_incorrect,
        "rubric_sha256": rubric.sha256,
        "sense_checked": True,
        "translations_checked": True,
        "examples_checked": True,
        "rubric_checked": True,
    }

    def bind(*rows):
        raw = json.dumps(
            {
                "version": reviewed.VERSION,
                "snapshot_sha256": store.snapshot_sha256,
                "resources": {k: v[1] for k, v in RESOURCES.items()},
                "decisions": rows,
            }
        ).encode()
        return reviewed.bind((entry,), store.snapshot_sha256, raw, _sha(raw))

    held = {**decision, "decision": "hold"}
    assert bind(held) == ()
    for changes in (
        {"role": "assistant"},
        {"translations_checked": False},
        {"accepted": ["changed"]},
    ):
        with pytest.raises(ValueError):
            bind({**decision, **changes})
    with pytest.raises(ValueError):
        bind(decision, held)
    items = bind(decision)

    def attempt(day, response):
        output = []

        def read(_):
            if day:
                assert "meaning" not in output
            return response

        run_session(
            store,
            replace(CONFIG, new_limit=0),
            read=read,
            write=output.append,
            clock=lambda: day * 86400,
            reviewed=items,
        )
        return output

    attempt(0, ":quit")
    assert store.context_attempts("local") == ()
    attempt(0, "يك كار")
    assert "No contextual recall due." in attempt(1, "bad")
    attempt(3, "بدون کار")
    attempt(4, "other")
    attempt(5, ":skip")
    assert [r[1] for r in store.context_attempts("local")] == [
        "matched",
        "known_incorrect",
        "unknown",
        "abstained",
    ]
    assert (
        store.context_attempts("other")
        == store.history("local")
        == store.contextual_history("local")
        == ()
    )
    assert bind({**decision, "reviewed_at": "2026-02-01"})[0].revision != items[0].revision


def test_family_practice_isolated_and_reopens(files):
    from contextlib import closing
    from types import SimpleNamespace

    from english_exam import m4_family as family

    step = {
        "form": "happiness",
        "written_base": "happi",
        "base": "happy",
        "affix": "ness",
        "position": "suffix",
        "meaning_fa": "state",
        "review_note": "spelling",
    }
    lesson = {
        "morphology_status": "reviewed_step",
        "morphology": step,
        "practice": "Find happiness.",
        "practice_span": [5, 14],
        "target": "happiness",
        "pos": "noun",
        "practice_fa": "translation",
        "source_question_id": "q",
    }
    probe = {
        "target": "kindness",
        "sentence": "Show kindness.",
        "meaning_fa": "meaning",
        "translation_fa": "translation",
        "explanation_fa": "why",
    }

    def entry(row):
        return SimpleNamespace(lesson=row, transfer=probe, unit=SimpleNamespace(key=(A, "a")))

    items = family.build([entry(lesson)])
    assert (
        family.build([entry(lesson), entry({**lesson, "morphology": {**step, "base": "other"}})])
        == []
    )
    with pytest.raises(ValueError):
        family.build([entry({**lesson, "practice": "Find happiness. Happiness!"})])

    def run(db, *answers, at=100):
        output = []
        inputs = iter(answers)

        def read(prompt):
            if "Produce" in prompt:
                assert "happiness" not in str(output)
            return next(inputs)

        run_session(
            db,
            replace(CONFIG, new_limit=0),
            read=read,
            write=output.append,
            clock=lambda: at,
            family=items,
        )
        return output

    with closing(EvidenceEventStore(*files)) as db:
        run(db, ":form", "happy", ":quit")
        assert all(r[1] == "exposure" for r in db.family_history("local"))
        run(db, ":form", "happyness", "-ness")
        run(db, ":infer", "guess", "partial")
    with closing(EvidenceEventStore(*files)) as db:
        assert "No available family activity." in run(db, ":infer")
        assert "No available family activity." in run(db, ":form")
        run(db, ":form", "Happiness", ":skip", at=86500)
        assert [r[2] for r in db.family_history("local") if r[1] != "exposure"] == [
            "mismatch",
            "matched",
            "partial",
            "matched",
            "unknown",
        ]
        assert (
            db.history("local")
            == db.contextual_history("local")
            == db.family_history("other")
            == ()
        )


def test_display_before_interruption_blocks_family_probe(files):
    from contextlib import closing

    from english_exam.m4_exam_activity import ExamActivity
    from english_exam.m4_family import word_id

    exam = ExamActivity(
        "qid", "reading", "A kindness.", "Why?", ("one", "two"), 2, "secret", "d" * 64
    )
    config = replace(CONFIG, new_limit=0)
    with closing(EvidenceEventStore(*files)) as db:
        replies = iter(("reading", ":quit"))
        run_session(
            db,
            config,
            read=lambda _: next(replies),
            write=lambda _: None,
            clock=lambda: 42,
            exams=(exam,),
        )
    with closing(EvidenceEventStore(*files)) as db:
        assert word_id("kindness") in db.displayed_words("local")
        assert word_id("secret") not in db.displayed_words("local")
        assert not db.displayed_words("other")
        assert not db.exam_history("local")
        output = []
        run_session(
            db,
            config,
            read=lambda _: ":infer",
            write=output.append,
            clock=lambda: 50,
            family=[{"unit": [A, "a"], "revision": "a" * 64, "probe": {"target": "kindness"}}],
        )
        assert "No available family activity." in output


def test_budget_does_not_skip_expensive_due_item():
    from english_exam.m4_session_tools import budget

    plan = [(A, "a", "Review"), (A, "b", "New")]
    types = {(A, "a"): "STRATEGY_PRACTICE", (A, "b"): "MEANING_RECALL"}
    assert budget(plan, 60, types) == ([], 60)
    assert budget(plan, 90, types) == (plan[:1], 0)
    assert budget(plan, 150, types) == (plan, 0)
    with pytest.raises(ValueError):
        budget(plan, -1, types)


def test_phrase_answers_do_not_create_review_credit(store):
    from english_exam.m4_session_tools import phrase_practice

    item = {
        "revision": "b" * 64,
        "study": "study",
        "study_fa": "translation",
        "prompt": "fill ____",
        "answer": "fill in",
        "feedback": "fill in",
        "translation": "meaning",
    }
    for answer in (":quit", "out", ":skip", "IN"):
        output = []
        replies = iter((":phrase", answer))
        phrase_practice(
            [item],
            store,
            "local",
            lambda _, replies=replies: next(replies),
            output.append,
            lambda: 12,
        )
        if answer == ":quit":
            assert "fill in" not in output
    assert [r[1] for r in store.phrase_history("local")] == ["unassessed", "unknown", "matched"]
    assert store.history("local") == store.phrase_history("other") == ()
