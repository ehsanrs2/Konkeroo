import hashlib
import json

import pytest

from english_exam.m4_affix_profile import affix_profile, main

PIN = "a" * 64
REVIEW = "b" * 64


@pytest.fixture
def source():
    def row(word, count, years):
        return {
            "token": word,
            "count": count,
            "year_counts": years,
            "role_counts": {"reading:stem": count},
        }

    return {
        "version": "lexical-candidates-v1",
        "snapshot_sha256": "c" * 64,
        "type_count": 5,
        "tokens": [
            row("refill", 2, {"1399": 1, "1400": 1}),
            row("repaint", 3, {"1400": 2, "1401": 1}),
            row("fillable", 1, {"1400": 1}),
            row("reliable", 4, {"1400": 4}),
            row("fill", 3, {"1400": 3}),
        ],
    }


def member(form, base, written=None):
    return {
        "form": form,
        "base": base,
        "written_base": base if written is None else written,
        "review_note": "Synthetic explicit analysis",
    }


@pytest.fixture
def review():
    return {
        "version": "affix-review-v1",
        "profile_sha256": PIN,
        "status": "ASSISTANT_PROVISIONAL",
        "patterns": [
            {
                "id": "re-repeat",
                "position": "prefix",
                "affix": "re",
                "meaning_en": "again",
                "meaning_fa": "دوباره",
                "members": [member("refill", "fill"), member("repaint", "paint")],
            },
            {
                "id": "able-capacity",
                "position": "suffix",
                "affix": "able",
                "meaning_en": "capable",
                "meaning_fa": "قابل",
                "members": [member("fillable", "fill"), member("reliable", "rely", "reli")],
            },
        ],
    }


def test_exact_counts_written_base_and_missing_base(source, review):
    before = json.dumps(source, sort_keys=True)
    result = affix_profile(source, review, PIN, REVIEW)
    assert result["pattern_count"] == 2
    assert result["covered_surface_types"] == 4
    assert result["covered_surface_occurrences"] == 10
    patterns = {row["id"]: row for row in result["patterns"]}
    prefix = patterns["re-repeat"]
    assert prefix["distinct_bases"] == 2
    assert prefix["observed_bases"] == 1
    assert prefix["year_range"] == 3
    assert prefix["year_counts"] == {"1399": 1, "1400": 3, "1401": 1}
    assert prefix["role_counts"] == {"reading:stem": 5}
    assert prefix["members"][1]["base_observed"] is False
    suffix = patterns["able-capacity"]
    assert suffix["members"][1]["written_base"] == "reli"
    assert json.dumps(source, sort_keys=True) == before


@pytest.mark.parametrize(
    "case",
    ["pin", "duplicate", "absent", "spelling", "position", "count", "empty", "overlap"],
)
def test_invalid_review_rejected(source, review, case):
    pattern = review["patterns"][0]
    if case == "pin":
        review["profile_sha256"] = REVIEW
    elif case == "duplicate":
        review["patterns"].append(pattern)
    elif case == "absent":
        pattern["members"].append(member("rebuild", "build"))
    elif case == "spelling":
        pattern["members"][0]["written_base"] = "paint"
    elif case == "position":
        pattern["position"] = "infix"
    elif case == "count":
        source["tokens"][0]["year_counts"]["1399"] = 20
    elif case == "empty":
        pattern["members"] = []
    else:
        pattern["members"].append(pattern["members"][0])
    with pytest.raises(ValueError):
        affix_profile(source, review, PIN, REVIEW)


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_pinned_cli_exclusive_and_deterministic(source, review, tmp_path, capsys):
    profile, reviewed = tmp_path / "source.json", tmp_path / "review.json"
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
    output = capsys.readouterr()
    assert "refill" not in output.out
    assert str(profile) not in output.err
