import hashlib
import json
import sqlite3

import pytest
import test_m4_corpus_profile

from english_exam.m4_priority_benchmark import benchmark, evaluate, main, rank

content = test_m4_corpus_profile.content


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_rank_frequency_range_dispersion_and_option_roles():
    documents = [
        (1391, "reading", "passage", None, "rare rare rare rare steady"),
        (1392, "reading", "passage", None, "steady water water"),
        (1392, "vocabulary", "option", 1, "target"),
        (1391, "cloze", "option", 2, "target"),
        (1391, "vocabulary", "stem", 3, "target steady"),
    ]
    rankings = rank(documents)
    assert rankings["frequency"][0] == "rare"
    assert rankings["year_range"][0] == "steady"
    assert rankings["dispersion_adjusted"][0] == "steady"
    assert rankings["direct_question_range"][0] == "target"
    assert rankings["exam_option_frequency"][0] == "target"
    assert rankings["exam_option_year_range"][0] == "target"
    assert rank(list(reversed(documents))) == rankings


def test_tie_break_and_exclusion():
    documents = [(1391, "reading", "passage", None, "zebra apple the however")]
    result = rank(documents, frozenset({"the"}))
    assert all(words == ["apple", "however", "zebra"] for words in result.values())


def test_future_terms_cannot_enter_any_ranking():
    documents = [
        (1391, "vocabulary", "option", 1, "river the however"),
        (1402, "reading", "passage", None, "river novel novel"),
        (1404, "vocabulary", "option", 1, "river future the however"),
    ]
    result = evaluate(documents)
    assert result["scopes"]["all_forms"]["development_types"] == 3
    assert result["scopes"]["without_function_hints"]["development_types"] == 2
    for scope in result["scopes"].values():
        test = scope["evaluation"]["test"]
        ceiling = test["denominators"]["all"]["development_ceiling"]
        assert ceiling["covered_types"] == scope["development_types"]
        for policy in test["policies"].values():
            assert policy["50"]["coverage"]["all"] == ceiling
            assert policy["50"]["selected_types"] == scope["development_types"]
    changed = [*documents, (1402, "reading", "passage", None, "future " * 1000)]
    after = evaluate(changed)
    for key in result["scopes"]:
        assert (
            after["scopes"][key]["evaluation"]["test"]
            == (result["scopes"][key]["evaluation"]["test"])
        )
    assert "future" not in json.dumps(result)


@pytest.mark.parametrize("year", [1390, 1406])
def test_invalid_year_rejected(year):
    with pytest.raises(ValueError, match="year"):
        evaluate([(year, "vocabulary", "option", 1, "river")])


def test_empty_partition_rejected():
    with pytest.raises(ValueError, match="partition"):
        evaluate([(1391, "vocabulary", "option", 1, "river")])


def _prepare(path):
    con = sqlite3.connect(path)
    try:
        with con:
            for year in (1402, 1404):
                con.execute(
                    "INSERT INTO exam_question SELECT ?, question_number, section, stem, "
                    "passage_id, content_review_status FROM exam_question WHERE year=1401",
                    (year,),
                )
                con.execute(
                    "INSERT INTO exam_option SELECT ?, question_number, position, body "
                    "FROM exam_option WHERE year=1401",
                    (year,),
                )
    finally:
        con.close()


def test_pinned_cli_private_aggregate_output(content, tmp_path, capsys):
    _prepare(content)
    pin = _digest(content)
    result = benchmark(content, pin)
    assert result["partitions"]["development"]["documents"] == 21
    assert result["partitions"]["test"]["documents"] == 5
    assert result["snapshot_sha256"] == pin
    args = ["--content", str(content), "--content-sha256", pin, "--output"]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert json.loads(first.read_bytes()) == result
    assert b"river" not in first.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(content)]) == 1
    assert _digest(content) == pin
    args[args.index("--content-sha256") + 1] = "f" * 64
    missing = tmp_path / "missing.json"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()
    captured = capsys.readouterr()
    assert "river" not in captured.out
    assert str(content) not in captured.err
