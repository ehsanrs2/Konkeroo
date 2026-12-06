import hashlib
import json
import sqlite3

import pytest

from english_exam.m4_context_authoring import main as authoring_main
from english_exam.m4_context_authoring import packet
from english_exam.m4_context_bank import _index, _source, _span, bank, main


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return _digest(path)


@pytest.fixture
def inputs(tmp_path):
    content = tmp_path / "content.db"
    con = sqlite3.connect(content)
    try:
        with con:
            con.executescript("""
                CREATE TABLE learning_unit (artifact_sha256 TEXT, unit_id TEXT,
                    knowledge_sha256 TEXT, concept_id TEXT, unit_type TEXT,
                    review_eligibility TEXT);
                INSERT INTO learning_unit VALUES ('a','u','k','c','MEANING_RECALL',
                    'PRIVATE_PILOT_ONLY');
                CREATE TABLE learning_unit_prompt AS
                    SELECT *, 'Meaning of refill?' AS prompt FROM learning_unit;
                CREATE TABLE language_concept (artifact_sha256 TEXT, concept_id TEXT,
                    label_en TEXT, meaning_fa TEXT, kind TEXT);
                INSERT INTO language_concept VALUES ('k','c','refill','پر کردن مجدد','vocabulary');
                CREATE TABLE concept_cluster_member (knowledge_sha256 TEXT, concept_id TEXT,
                    audit_sha256 TEXT, cluster_id TEXT);
                INSERT INTO concept_cluster_member VALUES ('k','c','audit','prior');
                CREATE TABLE sense_review_mapping (prior_audit_sha256 TEXT, prior_cluster_id TEXT,
                    review_sha256 TEXT, cluster_id TEXT);
                INSERT INTO sense_review_mapping VALUES ('audit','prior','review','cluster');
                CREATE TABLE exam_question (question_id TEXT, year INTEGER, question_number INTEGER,
                    stem TEXT, content_review_status TEXT);
                INSERT INTO exam_question VALUES ('q',1400,1,'Please refill the empty container.',
                    'OWNER_CONFIRMED_TRANSCRIPTION');
                CREATE TABLE exam_option (year INTEGER, question_number INTEGER,
                    position INTEGER, body TEXT);
                INSERT INTO exam_option VALUES (1400,1,1,'refill');
                CREATE TABLE question_concept (artifact_sha256 TEXT, concept_id TEXT,
                    question_id TEXT, source_kind TEXT, source_ref TEXT,
                    source_start INTEGER, source_end INTEGER, source_excerpt TEXT, derivation TEXT);
                INSERT INTO question_concept VALUES ('k','c','q','option','q:1',0,6,'refill',
                    'SOURCE_ANCHORED_CONCEPT');
                """)
    finally:
        con.close()
    pin = _digest(content)
    identity = {
        "artifact_sha256": "a",
        "unit_id": "u",
        "cluster_id": "cluster",
        "prompt_sha256": hashlib.sha256(b"Meaning of refill?").hexdigest(),
    }
    unit = {
        "version": "unit-lexical-candidates-v1",
        "snapshot_sha256": pin,
        "review_sha256": "review",
        "audit_sha256": "audit",
        "lexical_profile_sha256": "lex",
        "eligible_units": 1,
        "units": [
            {
                **identity,
                "status": "exact_label_candidate",
                "surface_features": {"token": "refill"},
            }
        ],
    }
    affix = {
        "version": "affix-candidates-v1",
        "snapshot_sha256": pin,
        "profile_sha256": "lex",
        "patterns": [
            {
                "id": "re-repeat",
                "position": "prefix",
                "affix": "re",
                "meaning_en": "again",
                "meaning_fa": "دوباره",
                "members": [{"form": "refill", "base": "fill"}],
            }
        ],
    }
    review = {
        "version": "context-lesson-review-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "snapshot_sha256": pin,
        "lessons": [
            {
                **identity,
                "target": "refill",
                "meaning_fa": "پر کردن مجدد",
                "pos": "Verb",
                "source_question_id": "q",
                "source_ref": "q:1",
                "study": "Please refill the empty container.",
                "study_fa": "ظرف خالی را دوباره پر کنید.",
                "practice": "We must refill the tank tomorrow.",
                "practice_fa": "فردا باید مخزن را دوباره پر کنیم.",
                "origin": "AUTHORED_PROVISIONAL",
                "affix_pattern": "re-repeat",
                "morphology_status": "reviewed_step",
            }
        ],
    }
    return content, unit, affix, review


def _args(tmp_path, inputs):
    content, unit, affix, review = inputs
    up, ap, rp = (tmp_path / name for name in ("unit.json", "affix.json", "review.json"))
    u, a = _write(up, unit), _write(ap, affix)
    review.update(unit_profile_sha256=u, affix_profile_sha256=a)
    r = _write(rp, review)
    return content, _digest(content), up, u, ap, a, rp, r


def test_bank_exact_identity_spans_and_affix(tmp_path, inputs):
    args = _args(tmp_path, inputs)
    result = bank(*args)
    assert result["lesson_count"] == 1
    assert result["morphology_count"] == 1
    row = result["lessons"][0]
    assert row["source_span"] == {"kind": "option", "start": 0, "end": 6}
    assert row["study_span"] == [7, 13]
    assert row["practice_span"] == [8, 14]
    assert row["morphology"]["base"] == "fill"
    assert _digest(args[0]) == args[1]


def test_unresolved_not_forced(tmp_path, inputs):
    inputs[3]["lessons"][0].update(morphology_status="unresolved", affix_pattern=None)
    result = bank(*_args(tmp_path, inputs))
    assert result["morphology_count"] == 0
    assert result["lessons"][0]["morphology"] is None


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("unit_id", "gated"),
        ("cluster_id", "wrong"),
        ("meaning_fa", "wrong"),
        ("prompt_sha256", "wrong"),
        ("source_ref", "q:2"),
        ("study", "refill"),
        ("practice", "Please refill the empty container."),
        ("origin", "EXAM_SOURCE"),
        ("affix_pattern", "wrong"),
    ],
)
def test_invalid_lesson_rejected(tmp_path, inputs, field, value):
    inputs[3]["lessons"][0][field] = value
    with pytest.raises((ValueError, KeyError)):
        bank(*_args(tmp_path, inputs))


def test_both_eligibility_gates(tmp_path, inputs):
    content, unit, affix, review = inputs
    con = sqlite3.connect(content)
    try:
        with con:
            con.execute("UPDATE learning_unit SET review_eligibility='REVIEW_REQUIRED'")
    finally:
        con.close()
    for obj in (unit, affix, review):
        obj["snapshot_sha256"] = _digest(content)
    with pytest.raises(ValueError, match="eligible mapping"):
        bank(*_args(tmp_path, inputs))


def test_span_and_duplicate_checks():
    with pytest.raises(ValueError):
        _span("Refill the tank and refill the bottle.", "refill")
    with pytest.raises(ValueError):
        _index([{"id": 1}, {"id": 1}], ("id",))


def test_source_rejects_unconfirmed_transcription(inputs):
    con = sqlite3.connect(inputs[0])
    try:
        con.execute("UPDATE exam_question SET content_review_status='PENDING'")
        with pytest.raises(ValueError, match="source link"):
            _source(con, ("k", "c"), inputs[3]["lessons"][0])
    finally:
        con.close()


def test_cli_exclusive_and_pinned(tmp_path, inputs, capsys):
    values = _args(tmp_path, inputs)
    argv = []
    for name, path, pin in zip(
        ("content", "unit-profile", "affix-profile", "review"),
        values[::2],
        values[1::2],
        strict=True,
    ):
        argv.extend([f"--{name}", str(path), f"--{name}-sha256", pin])
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*argv, "--output", str(first)]) == 0
    assert main([*argv, "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*argv, "--output", str(first)]) == 1
    argv[argv.index("--review-sha256") + 1] = "wrong"
    missing = tmp_path / "missing.json"
    assert main([*argv, "--output", str(missing)]) == 1
    assert not missing.exists()
    output = capsys.readouterr()
    assert "refill" not in output.out
    assert str(tmp_path) not in output.err


@pytest.fixture
def authoring_inputs(tmp_path, inputs):
    content, unit, affix, review = inputs
    con = sqlite3.connect(content)
    try:
        with con:
            con.executescript("""
                INSERT INTO learning_unit VALUES ('a','v','k','d','MEANING_RECALL',
                    'PRIVATE_PILOT_ONLY');
                INSERT INTO learning_unit_prompt
                    SELECT *, 'Meaning of repaint?' FROM learning_unit WHERE unit_id='v';
                INSERT INTO language_concept VALUES ('k','d','repaint','رنگ کردن دوباره',
                    'vocabulary');
                INSERT INTO concept_cluster_member VALUES ('k','d','audit','prior2');
                INSERT INTO sense_review_mapping VALUES ('audit','prior2','review','cluster2');
                INSERT INTO question_concept VALUES ('k','d','q','option','q:2',0,7,'repaint',
                    'SOURCE_ANCHORED_CONCEPT');
                INSERT INTO exam_option VALUES (1400,1,2,'repaint');
                """)
    finally:
        con.close()
    pin = _digest(content)
    for obj in (unit, affix, review):
        obj["snapshot_sha256"] = pin
    unit["units"].append(
        {
            **unit["units"][0],
            "unit_id": "v",
            "cluster_id": "cluster2",
            "prompt_sha256": hashlib.sha256(b"Meaning of repaint?").hexdigest(),
            "surface_features": {"token": "repaint"},
        }
    )
    for row in unit["units"]:
        row.update(kind="vocabulary", unit_type="MEANING_RECALL", source_count=1)
        row["surface_features"].update(
            category="content_candidate", candidate_clusters=[row["cluster_id"]]
        )
    unit.update(eligible_units=2, status_counts={"exact_label_candidate": 2})
    args = _args(tmp_path, inputs)
    existing = bank(*args)
    bp = tmp_path / "bank.json"
    return (*args[:4], bp, _write(bp, existing))


def test_authoring_packet_preserves_existing_and_links_uncovered(authoring_inputs):
    args = authoring_inputs
    result = packet(*args)
    assert result["dispositions"] == {"existing_lesson": 1, "selected_for_authoring": 1}
    row = result["candidates"][0]
    assert row["unit_id"] == "v"
    assert row["target"] == "repaint"
    assert row["source_ref"] == "q:2"
    assert row["source_span"] == {"kind": "option", "start": 0, "end": 7}
    assert row["meaning_fa"] == "رنگ کردن دوباره"
    assert "study" not in row
    assert "pos" not in row
    assert result == packet(*args)
    for path, digest in zip(args[::2], args[1::2], strict=True):
        assert _digest(path) == digest


def test_authoring_rejects_bad_pin_and_limit(authoring_inputs):
    with pytest.raises(ValueError, match="digest"):
        packet(*authoring_inputs[:-1], "wrong")
    with pytest.raises(ValueError, match="limit"):
        packet(*authoring_inputs, limit=21)


def test_authoring_missing_features_visible(authoring_inputs):
    content, pin, up, _, bp, _ = authoring_inputs
    units = json.loads(up.read_text(encoding="utf-8"))
    units["units"][1].update(status="ambiguous_or_unlinked", surface_features=None)
    units["status_counts"] = {"exact_label_candidate": 1, "ambiguous_or_unlinked": 1}
    unit_pin = _write(up, units)
    existing = json.loads(bp.read_text(encoding="utf-8"))
    existing["unit_profile_sha256"] = unit_pin
    bank_pin = _write(bp, existing)
    result = packet(content, pin, up, unit_pin, bp, bank_pin)
    assert result["candidates"] == []
    assert result["dispositions"] == {"ambiguous_or_unlinked": 1, "existing_lesson": 1}


def test_authoring_cli_exclusive(authoring_inputs, tmp_path):
    argv = []
    for name, path, pin in zip(
        ("content", "unit-profile", "bank"),
        authoring_inputs[::2],
        authoring_inputs[1::2],
        strict=True,
    ):
        argv.extend([f"--{name}", str(path), f"--{name}-sha256", pin])
    first, second = tmp_path / "packet1.json", tmp_path / "packet2.json"
    assert authoring_main([*argv, "--output", str(first)]) == 0
    assert authoring_main([*argv, "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert authoring_main([*argv, "--output", str(first)]) == 1
