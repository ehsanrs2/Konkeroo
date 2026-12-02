import hashlib
import sqlite3
from collections import Counter

import pytest
import test_m4_corpus_profile

from english_exam.m4_phrase_profile import main, phrase_profile, phrases

content = test_m4_corpus_profile.content


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_windows_overlap_and_keep_surface_forms():
    assert Counter(phrases("River bank river bank water")) == Counter(
        {
            "river bank": 2,
            "bank river": 1,
            "river bank river": 1,
            "bank river bank": 1,
            "river bank river bank": 1,
            "bank water": 1,
            "river bank water": 1,
            "bank river bank water": 1,
        }
    )
    assert list(phrases("Don’t\tstop well-known")) == [
        "don't stop",
        "stop well-known",
        "don't stop well-known",
    ]


@pytest.mark.parametrize("gap", [". ", ", ", " (3) ... ", "\n", " — ", " 12 ", "_"])
def test_no_boundary_bridging(gap):
    assert list(phrases(f"river{gap}bank")) == []


def _prepare(path):
    con = sqlite3.connect(path)
    try:
        with con:
            con.executescript("""
                UPDATE exam_question SET stem='River bank water' WHERE section='vocabulary';
                UPDATE exam_question SET stem='River bank water'
                    WHERE year=1400 AND question_number=1;
                UPDATE exam_option SET body='river bank water'
                    WHERE year=1400 AND question_number=1 AND position=1;
                UPDATE exam_passage SET body='River bank water. Solo pair solo pair.'
                    WHERE passage_id='p';
                UPDATE exam_passage SET body='river (3) ... bank' WHERE passage_id='c';
                """)
    finally:
        con.close()


def test_repeated_documents_ranges_and_counts(content):
    _prepare(content)
    pin = _digest(content)
    result = phrase_profile(content, pin)
    rows = {row["phrase"]: row for row in result["candidates"]}
    assert result["documents"] == 21
    assert result["candidate_count"] == 3
    assert result["candidate_length_counts"] == {2: 2, 3: 1}
    assert rows["river bank"]["count"] == 4
    assert rows["river bank"]["document_range"] == 4
    assert rows["river bank"]["direct_question_range"] == 2
    assert rows["river bank"]["passage_range"] == 1
    assert rows["river bank"]["year_counts"] == {1400: 3, 1401: 1}
    assert rows["river bank"]["role_counts"] == {
        "reading:stem": 1,
        "reading:option": 1,
        "reading:passage": 1,
        "vocabulary:stem": 1,
    }
    assert "solo pair" not in rows
    assert "never count" not in rows
    assert phrase_profile(content, pin) == result
    assert _digest(content) == pin


def test_rejects_bad_source_structure(content):
    con = sqlite3.connect(content)
    try:
        with con:
            con.execute("DELETE FROM exam_option WHERE position=4")
    finally:
        con.close()
    with pytest.raises(ValueError, match="four options"):
        phrase_profile(content, _digest(content))


def test_cli_pinned_exclusive_private_output(content, tmp_path, capsys):
    _prepare(content)
    pin = _digest(content)
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    args = ["--content", str(content), "--content-sha256", pin, "--output"]
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(content)]) == 1
    assert _digest(content) == pin
    args[args.index("--content-sha256") + 1] = "f" * 64
    missing = tmp_path / "missing.json"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()
    captured = capsys.readouterr()
    assert "river bank" not in captured.out
    assert str(content) not in captured.err
