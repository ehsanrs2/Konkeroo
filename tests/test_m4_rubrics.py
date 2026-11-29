import hashlib
import json
import sqlite3
from dataclasses import replace

import pytest

from english_exam.m4_assessment import AnswerRubric, Choice, RetrievalSession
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
