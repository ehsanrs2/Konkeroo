import hashlib
import json

import pytest

from english_exam.m4_affix_curriculum import inventory, main
from english_exam.m4_affix_profile import affix_profile

PIN = "a" * 64
BANK_PIN = "b" * 64


@pytest.fixture
def inputs():
    source = {
        "version": "lexical-candidates-v1",
        "snapshot_sha256": "c" * 64,
        "type_count": 3,
        "tokens": [
            {
                "token": word,
                "count": 2,
                "year_counts": years,
                "role_counts": {"reading:stem": 2},
            }
            for word, years in (
                ("refill", {"1399": 1, "1400": 1}),
                ("repaint", {"1401": 2}),
                ("washable", {"1400": 2}),
            )
        ],
    }
    patterns = []
    for ident, position, affix, forms in (
        ("re-repeat", "prefix", "re", [("refill", "fill"), ("repaint", "paint")]),
        ("able-capacity", "suffix", "able", [("washable", "wash")]),
    ):
        patterns.append(
            {
                "id": ident,
                "position": position,
                "affix": affix,
                "meaning_en": "synthetic meaning",
                "meaning_fa": "معنی آزمایشی",
                "members": [
                    {
                        "form": form,
                        "base": base,
                        "written_base": base,
                        "review_note": "Synthetic explicit analysis",
                    }
                    for form, base in forms
                ],
            }
        )
    review = {
        "version": "affix-review-v1",
        "profile_sha256": PIN,
        "status": "ASSISTANT_PROVISIONAL",
        "patterns": patterns,
    }
    profile = affix_profile(source, review, PIN, PIN)
    pattern = next(row for row in profile["patterns"] if row["id"] == "re-repeat")
    member = next(row for row in pattern["members"] if row["form"] == "refill")
    fields = ("id", "position", "affix", "meaning_en", "meaning_fa")
    step = {**{field: pattern[field] for field in fields}, **member}
    lessons = [
        {
            "artifact_sha256": "revision",
            "unit_id": unit,
            "target": "refill",
            "origin": "AUTHORED_PROVISIONAL",
            "study": "Please refill the empty container.",
            "study_span": [7, 13],
            "practice": "We must refill the tank tomorrow.",
            "practice_span": [8, 14],
            "morphology_status": "reviewed_step" if linked else "unresolved",
            "affix_pattern": "re-repeat" if linked else None,
            "morphology": dict(step) if linked else None,
        }
        for unit, linked in (("one", True), ("two", True), ("three", False))
    ]
    bank = {
        "version": "context-lesson-bank-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "affix_profile_sha256": PIN,
        "snapshot_sha256": source["snapshot_sha256"],
        "lesson_count": 3,
        "eligible_units": 5,
        "morphology_count": 2,
        "lessons": lessons,
    }
    return profile, bank


def test_order_and_readiness_are_separate(inputs):
    before = json.dumps(inputs, sort_keys=True)
    result = inventory(*inputs, PIN, BANK_PIN)
    assert result["status"] == "AUTHORING_ONLY"
    assert result["linked_units"] == 2
    assert result["units_without_context_lesson"] == 2
    assert [row["unit_id"] for row in result["unresolved_units"]] == ["three"]
    first, second = result["patterns"]
    assert first["id"] == "re-repeat"
    assert first["year_range"] == 3
    assert [row["unit_id"] for row in first["lesson_units"]] == ["one", "two"]
    assert first["status"] == "NEEDS_AUTHORED_PROBE_AND_REVIEW"
    assert second["status"] == "NO_LINKED_CONTEXT_LESSON"
    assert json.dumps(inputs, sort_keys=True) == before


@pytest.mark.parametrize("case", ["pin", "span", "step", "count", "support", "duplicate"])
def test_mismatched_inventory_rejected(inputs, case):
    profile, bank = inputs
    if case == "pin":
        bank["affix_profile_sha256"] = BANK_PIN
    elif case == "span":
        bank["lessons"][0]["study_span"] = [0, 6]
    elif case == "step":
        bank["lessons"][0]["morphology"]["base"] = "wrong"
    elif case == "count":
        bank["morphology_count"] = 1
    elif case == "support":
        profile["patterns"][0]["year_range"] = 10
    else:
        bank["lessons"].append(bank["lessons"][0])
    with pytest.raises(ValueError):
        inventory(profile, bank, PIN, BANK_PIN)


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_cli_is_pinned_deterministic_and_exclusive(inputs, tmp_path):
    profile, bank = inputs
    pp, bp = tmp_path / "profile.json", tmp_path / "bank.json"
    profile_pin = _write(pp, profile)
    bank["affix_profile_sha256"] = profile_pin
    bank_pin = _write(bp, bank)
    args = [
        "--profile",
        str(pp),
        "--profile-sha256",
        profile_pin,
        "--bank",
        str(bp),
        "--bank-sha256",
        bank_pin,
        "--output",
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(bp)]) == 1
    assert hashlib.sha256(bp.read_bytes()).hexdigest() == bank_pin
    args[args.index("--bank-sha256") + 1] = "wrong"
    assert main([*args, str(tmp_path / "missing.json")]) == 1
    assert not (tmp_path / "missing.json").exists()
