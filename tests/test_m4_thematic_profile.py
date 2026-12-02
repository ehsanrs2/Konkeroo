import hashlib
import json
import sqlite3

import pytest
import test_m4_corpus_profile

from english_exam.m4_thematic_profile import main, thematic_profile

content = test_m4_corpus_profile.content
R = "b" * 64


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def reviewed(content):
    con = sqlite3.connect(content)
    try:
        with con:
            con.executescript("""
                UPDATE exam_passage SET body='River bank water. River bank.' WHERE passage_id='p';
                INSERT INTO exam_passage VALUES (1400, 'p2', 'reading',
                    'River bank water. River (3) ... bank.');
                UPDATE exam_question SET passage_id='p2'
                    WHERE year=1400 AND question_number=2;
                """)
    finally:
        con.close()
    pin = _digest(content)
    review = {
        "version": "thematic-review-v1",
        "snapshot_sha256": pin,
        "status": "ASSISTANT_PROVISIONAL",
        "themes": [
            {
                "id": "water",
                "label": "Waterways",
                "review_note": "Synthetic complementary theme",
                "passages": [
                    {"year": 1400, "passage_id": "p"},
                    {"year": 1400, "passage_id": "p2"},
                ],
                "members": ["river bank", "water", "river"],
            }
        ],
    }
    return content, pin, review


def test_exact_support_and_edges(reviewed):
    content, pin, review = reviewed
    before = json.dumps(review, sort_keys=True)
    result = thematic_profile(content, pin, review, R)
    assert result["theme_count"] == 1
    assert result["distinct_passages"] == 2
    assert result["distinct_expressions"] == 3
    assert result["memberships"] == 3
    assert result["edge_count"] == 3
    theme = result["themes"][0]
    rows = {row["expression"]: row for row in theme["members"]}
    assert rows["river bank"]["count"] == 3
    assert rows["river bank"]["passage_range"] == 2
    assert rows["river bank"]["year_range"] == 1
    assert rows["river bank"]["evidence"] == [
        {"year": 1400, "passage_id": "p", "count": 2},
        {"year": 1400, "passage_id": "p2", "count": 1},
    ]
    assert rows["river"]["count"] == 4
    assert all(edge["shared_passages"] == 2 for edge in theme["edges"])
    assert _digest(content) == pin
    assert json.dumps(review, sort_keys=True) == before


def test_overlap_between_themes_preserves_unique_totals(reviewed):
    content, pin, review = reviewed
    review["themes"].append({**review["themes"][0], "id": "second"})
    result = thematic_profile(content, pin, review, R)
    assert result["theme_count"] == 2
    assert result["distinct_passages"] == 2
    assert result["distinct_expressions"] == 3
    assert result["memberships"] == 6
    assert result["edge_count"] == 6


@pytest.mark.parametrize(
    "case",
    ["pin", "missing", "duplicate", "cloze", "unsupported", "member", "theme", "punctuation"],
)
def test_invalid_review_rejected(reviewed, case):
    content, pin, review = reviewed
    theme = review["themes"][0]
    if case == "pin":
        review["snapshot_sha256"] = R
    elif case == "missing":
        theme["passages"][1]["passage_id"] = "missing"
    elif case == "duplicate":
        theme["passages"].append(theme["passages"][0])
    elif case == "cloze":
        theme["passages"][1]["passage_id"] = "c"
    elif case == "unsupported":
        theme["members"].append("stream")
    elif case == "member":
        theme["members"].append("water")
    elif case == "theme":
        review["themes"].append(theme)
    else:
        theme["members"].append("river, bank")
    with pytest.raises(ValueError):
        thematic_profile(content, pin, review, R)


def test_cli_pinned_deterministic_private_output(reviewed, tmp_path, capsys):
    content, pin, review = reviewed
    reviewed_path = tmp_path / "review.json"
    reviewed_path.write_text(json.dumps(review), encoding="utf-8")
    review_pin = _digest(reviewed_path)
    args = [
        "--content",
        str(content),
        "--content-sha256",
        pin,
        "--review",
        str(reviewed_path),
        "--review-sha256",
        review_pin,
        "--output",
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(content)]) == 1
    assert _digest(content) == pin
    assert _digest(reviewed_path) == review_pin
    args[args.index("--review-sha256") + 1] = "f" * 64
    missing = tmp_path / "missing.json"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()
    output = capsys.readouterr()
    assert "river" not in output.out
    assert str(content) not in output.err
