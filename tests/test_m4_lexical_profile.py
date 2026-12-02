import hashlib
import sqlite3

import pytest
import test_m4_corpus_profile

from english_exam.m4_corpus_profile import profile
from english_exam.m4_lexical_profile import classify, lexical_profile, main

content = test_m4_corpus_profile.content
R, A = "a" * 64, "b" * 64


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _prepare(path):
    con = sqlite3.connect(path)
    try:
        with con:
            con.executescript("""
                UPDATE exam_question SET stem='The river can flow if water rises however'
                WHERE year=1400 AND question_number=1;
                CREATE TABLE learning_unit (
                    artifact_sha256 TEXT, unit_id TEXT, knowledge_sha256 TEXT,
                    concept_id TEXT, review_eligibility TEXT, unit_type TEXT
                );
                CREATE TABLE concept_cluster_member (
                    knowledge_sha256 TEXT, concept_id TEXT, audit_sha256 TEXT, cluster_id TEXT
                );
                CREATE TABLE sense_review_mapping (
                    prior_audit_sha256 TEXT, prior_cluster_id TEXT,
                    review_sha256 TEXT, cluster_id TEXT
                );
                CREATE TABLE sense_review_cluster (
                    review_sha256 TEXT, cluster_id TEXT, kind TEXT, label_en TEXT
                );
                """)
            for number, label, kind, eligibility, unit_type in (
                (1, "river", "vocabulary", "PRIVATE_PILOT_ONLY", "MEANING_RECALL"),
                (2, "river", "vocabulary", "PRIVATE_PILOT_ONLY", "MEANING_RECALL"),
                (3, "water", "vocabulary", "PRIVATE_PILOT_ONLY", "MEANING_RECALL"),
                (4, "can", "vocabulary", "PRIVATE_PILOT_ONLY", "MEANING_RECALL"),
                (5, "stream", "vocabulary", "REVIEW_REQUIRED", "MEANING_RECALL"),
                (6, "bank", "grammar", "PRIVATE_PILOT_ONLY", "GRAMMAR_APPLICATION"),
                (7, "flow (verb)", "vocabulary", "PRIVATE_PILOT_ONLY", "MEANING_RECALL"),
            ):
                unit = str(number)
                con.execute(
                    "INSERT INTO learning_unit VALUES ('a', ?, 'k', ?, ?, ?)",
                    (unit, unit, eligibility, unit_type),
                )
                con.execute(
                    "INSERT INTO concept_cluster_member VALUES ('k', ?, ?, ?)", (unit, A, unit)
                )
                con.execute(
                    "INSERT INTO sense_review_mapping VALUES (?, ?, ?, ?)", (A, unit, R, unit)
                )
                con.execute(
                    "INSERT INTO sense_review_cluster VALUES (?, ?, ?, ?)", (R, unit, kind, label)
                )
    finally:
        con.close()
    return _digest(path)


@pytest.mark.parametrize(
    ("word", "links", "expected"),
    [
        ("the", (), "function_candidate"),
        ("however", (), "logical_candidate"),
        ("not", (), "logical_candidate"),
        ("can", (), "ambiguous"),
        ("while", (), "ambiguous"),
        ("the", ("1",), "ambiguous"),
        ("however", ("1",), "ambiguous"),
        ("river", ("1", "2"), "ambiguous"),
        ("river", ("1",), "content_candidate"),
        ("computer", (), "unclassified"),
    ],
)
def test_candidate_categories(word, links, expected):
    assert classify(word, links) == expected


def test_private_profile_preserves_counts_and_exact_eligible_links(content):
    pin = _prepare(content)
    source = profile(content, pin)
    result = lexical_profile(content, pin, R, A)
    rows = {item["token"]: item for item in result["tokens"]}
    assert rows["river"]["candidate_clusters"] == ["1", "2"]
    assert rows["river"]["category"] == "ambiguous"
    assert rows["water"]["category"] == "content_candidate"
    assert rows["can"]["category"] == "ambiguous"
    assert rows["if"]["logical_hint"] is True
    assert rows["however"]["category"] == "logical_candidate"
    for word in ("stream", "bank", "flow", "rises"):
        assert rows[word]["candidate_clusters"] == []
        assert rows[word]["category"] == "unclassified"
    assert sum(result["category_types"].values()) == source["type_count"]
    assert sum(result["category_occurrences"].values()) == source["token_count"]
    for row, original in zip(result["tokens"], source["tokens"], strict=True):
        assert {key: row[key] for key in original} == original
    assert result["role_totals"] == source["role_totals"]
    assert result["year_totals"] == source["year_totals"]
    assert _digest(content) == pin


@pytest.mark.parametrize(
    "statement",
    [
        "DELETE FROM sense_review_mapping WHERE prior_cluster_id='1'",
        "INSERT INTO sense_review_mapping SELECT * FROM sense_review_mapping LIMIT 1",
    ],
)
def test_incomplete_or_duplicate_mapping(content, statement):
    _prepare(content)
    con = sqlite3.connect(content)
    try:
        with con:
            con.execute(statement)
    finally:
        con.close()
    with pytest.raises(ValueError, match="cluster mapping"):
        lexical_profile(content, _digest(content), R, A)


def test_cli_deterministic_private_output(content, tmp_path, capsys):
    pin = _prepare(content)
    args = [
        "--content",
        str(content),
        "--content-sha256",
        pin,
        "--review-sha256",
        R,
        "--audit-sha256",
        A,
        "--output",
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(content)]) == 1
    assert first.read_bytes() == second.read_bytes()
    assert _digest(content) == pin
    args[args.index("--review-sha256") + 1] = "f" * 64
    missing = tmp_path / "missing.json"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()
    output = capsys.readouterr()
    assert "river" not in output.out
    assert str(content) not in output.err
