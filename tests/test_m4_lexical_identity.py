import hashlib
import json

import pytest

from english_exam.m4_lexical_identity import identity_profile, main

PIN = "a" * 64
REVIEW = "b" * 64


def _row(word, count, years):
    return {
        "token": word,
        "count": count,
        "role_counts": {"reading:stem": count},
        "year_counts": years,
        "candidate_clusters": ["private-id"],
    }


@pytest.fixture
def source():
    return {
        "version": "lexical-candidates-v1",
        "snapshot_sha256": "c" * 64,
        "type_count": 5,
        "tokens": [
            _row("river", 3, {"1400": 2, "1401": 1}),
            _row("rivers", 4, {"1400": 1, "1402": 3}),
            _row("activity", 1, {"1401": 1}),
            _row("activities", 2, {"1401": 2}),
            _row("riverbed", 1, {"1400": 1}),
        ],
    }


@pytest.fixture
def review():
    return {
        "version": "noun-inflection-review-v1",
        "profile_sha256": PIN,
        "status": "ASSISTANT_PROVISIONAL",
        "pairs": [
            {"base": "river", "plural": "rivers", "review_note": "Synthetic review"},
            {"base": "activity", "plural": "activities", "review_note": "Synthetic review"},
        ],
    }


def test_group_counts_and_union_years_without_identity_merge(source, review):
    before = json.dumps(source, sort_keys=True)
    result = identity_profile(source, review, PIN, REVIEW)
    assert result["group_count"] == 2
    assert result["covered_surface_types"] == 4
    assert result["covered_surface_occurrences"] == 10
    assert [group["base"] for group in result["groups"]] == ["activity", "river"]
    river = result["groups"][1]
    assert river["relation"] == "noun_plural_candidate"
    assert river["surface_count"] == 7
    assert river["year_counts"] == {"1400": 3, "1401": 1, "1402": 3}
    assert river["year_range"] == 3
    assert river["role_counts"] == {"reading:stem": 7}
    assert "candidate_clusters" not in river
    assert json.dumps(source, sort_keys=True) == before


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("plural", "riverbed"),
        ("plural", "unknown"),
        ("plural", "river"),
        ("review_note", ""),
    ],
)
def test_invalid_pair(source, review, field, value):
    review["pairs"][0][field] = value
    with pytest.raises(ValueError):
        identity_profile(source, review, PIN, REVIEW)


def test_overlapping_pair_rejected(source, review):
    review["pairs"].append(review["pairs"][0])
    with pytest.raises(ValueError, match="overlapping"):
        identity_profile(source, review, PIN, REVIEW)


def test_review_pin_mismatch(source, review):
    with pytest.raises(ValueError, match="pin"):
        identity_profile(source, review, "d" * 64, REVIEW)


def test_duplicate_surface_rejected(source, review):
    source["tokens"].append(source["tokens"][0])
    with pytest.raises(ValueError, match="surface type"):
        identity_profile(source, review, PIN, REVIEW)


def test_count_mismatch_rejected(source, review):
    source["tokens"][0]["count"] = 20
    with pytest.raises(ValueError, match="counts"):
        identity_profile(source, review, PIN, REVIEW)


def _write(path, value):
    data = json.dumps(value, sort_keys=True).encode()
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def test_cli_pins_determinism_and_no_overwrite(source, review, tmp_path, capsys):
    profile = tmp_path / "profile.json"
    reviewed = tmp_path / "review.json"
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
    assert "river" not in captured.out
    assert str(profile) not in captured.err
