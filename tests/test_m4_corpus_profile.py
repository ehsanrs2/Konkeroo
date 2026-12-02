import hashlib
import json
import sqlite3

import pytest

from english_exam.m4_corpus_profile import main, profile, tokens


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def content(tmp_path):
    path = tmp_path / "source.db"
    con = sqlite3.connect(path)
    try:
        with con:
            con.executescript("""
                CREATE TABLE exam_question (
                    year INTEGER, question_number INTEGER, section TEXT, stem TEXT,
                    passage_id TEXT, content_review_status TEXT
                );
                CREATE TABLE exam_option (
                    year INTEGER, question_number INTEGER, position INTEGER, body TEXT
                );
                CREATE TABLE exam_passage (
                    year INTEGER, passage_id TEXT, kind TEXT, body TEXT
                );
                CREATE TABLE educational_explanation (body TEXT);
                INSERT INTO educational_explanation VALUES ('Never count me');
                INSERT INTO exam_passage VALUES (1400, 'p', 'reading', 'River river');
                INSERT INTO exam_passage VALUES (1400, 'c', 'cloze', 'River (3) ...');
                """)
            for year, number, section, stem, passage in (
                (1400, 1, "reading", "River flows", "p"),
                (1400, 2, "reading", "Water flows", "p"),
                (1400, 3, "cloze", None, "c"),
                (1401, 1, "vocabulary", "River bank", None),
            ):
                con.execute(
                    "INSERT INTO exam_question VALUES (?, ?, ?, ?, ?, ?)",
                    (year, number, section, stem, passage, "OWNER_CONFIRMED_TRANSCRIPTION"),
                )
                for position, body in enumerate(("river", "water", "stream", "water"), 1):
                    con.execute(
                        "INSERT INTO exam_option VALUES (?, ?, ?, ?)",
                        (year, number, position, body),
                    )
    finally:
        con.close()
    return path


def test_surface_token_contract():
    assert tokens("THE don't don’t well-known — 12 (4) ... Rivers") == [
        "the",
        "don't",
        "don't",
        "well-known",
        "rivers",
    ]


def test_role_and_year_counts_without_passage_duplication(content):
    pin = _digest(content)
    result = profile(content, pin)
    words = {row["token"]: row for row in result["tokens"]}
    river = words["river"]
    assert result["questions"] == 4
    assert result["options"] == 16
    assert result["passages"] == 2
    assert result["token_count"] == 25
    assert result["type_count"] == 5
    assert river["count"] == 9
    assert river["year_counts"] == {1400: 7, 1401: 2}
    assert river["year_range"] == 2
    assert river["direct_question_range"] == 4
    assert river["passage_range"] == 2
    assert river["document_range"] == 8
    assert river["role_counts"] == {
        "reading:stem": 1,
        "reading:option": 2,
        "reading:passage": 2,
        "cloze:option": 1,
        "cloze:passage": 1,
        "vocabulary:stem": 1,
        "vocabulary:option": 1,
    }
    assert words["water"]["direct_question_range"] == 4
    assert "never" not in words
    assert sum(row["count"] for row in words.values()) == result["token_count"]
    assert sum(result["role_totals"].values()) == result["token_count"]
    assert sum(result["year_totals"].values()) == result["token_count"]
    assert profile(content, pin) == result
    assert _digest(content) == pin


@pytest.mark.parametrize(
    "change",
    [
        "DELETE FROM exam_option WHERE year=1400 AND question_number=1 AND position=4",
        "UPDATE exam_question SET passage_id='missing' WHERE section='reading'",
        "UPDATE exam_question SET content_review_status='PENDING_OWNER_REVIEW'",
        "INSERT INTO exam_passage VALUES (1400, 'unused', 'reading', 'unused')",
        "INSERT INTO exam_option VALUES (1400, 999, 1, 'orphan')",
        "INSERT INTO exam_question SELECT * FROM exam_question LIMIT 1",
    ],
)
def test_invalid_structure_rejected(content, change):
    con = sqlite3.connect(content)
    try:
        with con:
            con.execute(change)
    finally:
        con.close()
    with pytest.raises(ValueError):
        profile(content, _digest(content))


def test_cli_exclusive_deterministic_private_output(content, tmp_path, capsys):
    digest = _digest(content)
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    args = ["--content", str(content), "--content-sha256", digest, "--output"]
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert json.loads(first.read_bytes())["snapshot_sha256"] == digest
    assert main([*args, str(first)]) == 1
    assert main([*args, str(content)]) == 1
    assert first.read_bytes() == second.read_bytes()
    assert _digest(content) == digest
    captured = capsys.readouterr()
    assert "river" not in captured.out
    assert str(content) not in captured.err
    missing = tmp_path / "missing.json"
    assert (
        main(["--content", str(content), "--content-sha256", "0" * 64, "--output", str(missing)])
        == 1
    )
    assert not missing.exists()


def test_checkpoint_required(content):
    pin = _digest(content)
    content.with_name(content.name + "-wal").touch()
    with pytest.raises(ValueError, match="checkpointed"):
        profile(content, pin)
