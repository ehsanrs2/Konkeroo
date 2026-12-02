import hashlib
import json

import pytest

from english_exam.m4_word_families import family_profile, main

PIN = "a" * 64
REVIEW = "b" * 64


@pytest.fixture
def source():
    def row(word, count, year):
        return {
            "token": word,
            "count": count,
            "role_counts": {"reading:stem": count},
            "year_counts": {year: count},
            "candidate_clusters": ["private-id"],
        }

    return {
        "version": "lexical-candidates-v1",
        "snapshot_sha256": "c" * 64,
        "type_count": 4,
        "tokens": [
            row("sing", 3, "1400"),
            row("sings", 2, "1400"),
            row("sang", 4, "1401"),
            row("singer", 9, "1402"),
        ],
    }


@pytest.fixture
def review():
    return {
        "version": "verb-family-review-v1",
        "profile_sha256": PIN,
        "status": "ASSISTANT_PROVISIONAL",
        "families": [
            {
                "base": "sing",
                "review_note": "Synthetic provisional relation review",
                "members": [
                    {"form": "sings", "relation": "regular_inflection"},
                    {"form": "sang", "relation": "irregular_inflection"},
                    {"form": "singer", "relation": "derivational_candidate"},
                ],
            }
        ],
    }


def test_inflections_exclude_derivatives_and_do_not_merge_clusters(source, review):
    before = json.dumps(source, sort_keys=True)
    result = family_profile(source, review, PIN, REVIEW)
    group = result["families"][0]
    assert group["inflection_surface_count"] == 9
    assert group["inflection_year_counts"] == {"1400": 5, "1401": 4}
    assert group["inflection_year_range"] == 2
    assert group["inflection_role_counts"] == {"reading:stem": 9}
    assert result["covered_surface_types"] == 4
    assert result["covered_surface_occurrences"] == 18
    assert result["relation_counts"] == {
        "regular_inflection": 1,
        "irregular_inflection": 1,
        "derivational_candidate": 1,
    }
    assert "private-id" not in json.dumps(result)
    assert json.dumps(source, sort_keys=True) == before


@pytest.mark.parametrize("case", ["missing", "overlap", "relation", "count", "pin", "empty"])
def test_invalid_family_rejected(source, review, case):
    members = review["families"][0]["members"]
    if case == "missing":
        members[0]["form"] = "missing"
    elif case == "overlap":
        review["families"].append(review["families"][0])
    elif case == "relation":
        members[0]["relation"] = "same_sense"
    elif case == "count":
        source["tokens"][0]["count"] = -1
    elif case == "pin":
        review["profile_sha256"] = REVIEW
    else:
        members.clear()
    with pytest.raises(ValueError):
        family_profile(source, review, PIN, REVIEW)


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_cli_deterministic_pinned_exclusive_output(source, review, tmp_path, capsys):
    profile, reviewed = tmp_path / "profile.json", tmp_path / "review.json"
    pin = _write(profile, source)
    review["profile_sha256"] = pin
    review_pin = _write(reviewed, review)
    args = [
        "--profile",
        str(profile),
        "--profile-sha256",
        pin,
        "--review",
        str(reviewed),
        "--review-sha256",
        review_pin,
        "--output",
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(profile)]) == 1
    assert hashlib.sha256(profile.read_bytes()).hexdigest() == pin
    assert hashlib.sha256(reviewed.read_bytes()).hexdigest() == review_pin
    args[args.index("--review-sha256") + 1] = "f" * 64
    missing = tmp_path / "missing.json"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()
    captured = capsys.readouterr()
    assert "singer" not in captured.out
    assert str(profile) not in captured.err
