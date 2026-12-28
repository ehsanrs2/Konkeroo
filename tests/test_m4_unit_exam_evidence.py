import copy

import pytest

from english_exam.m4_unit_exam_evidence import VERSION, validate_profile


def _profile():
    questions = [
        {
            "question_id": "1395-510A-Q03",
            "year": 1395,
            "section": "vocabulary",
            "source_kind": "option",
            "question_review_status": "OWNER_CONFIRMED_TRANSCRIPTION",
        },
        {
            "question_id": "1400-510A-Q18",
            "year": 1400,
            "section": "reading",
            "source_kind": "passage",
            "question_review_status": "PENDING_OWNER_REVIEW",
        },
    ]
    return {
        "version": VERSION,
        "snapshot_sha256": "a" * 64,
        "review_sha256": "b" * 64,
        "audit_sha256": "c" * 64,
        "eligible_units": 1,
        "units_with_source_questions": 1,
        "source_question_links": 2,
        "units": [
            {
                "artifact_sha256": "a" * 64,
                "unit_id": "unit-1",
                "source_question_count": 2,
                "year_counts": {"1395": 1, "1400": 1},
                "section_counts": {"reading": 1, "vocabulary": 1},
                "source_questions": questions,
            }
        ],
    }


def test_profile_validates_exact_pins_keys_and_aggregates():
    profile = _profile()
    rows = validate_profile(profile, "a" * 64, "b" * 64, "c" * 64, {("a" * 64, "unit-1")})
    assert rows[("a" * 64, "unit-1")]["source_question_count"] == 2
    with pytest.raises(ValueError, match="pins"):
        validate_profile(profile, "d" * 64, "b" * 64, "c" * 64, {("a" * 64, "unit-1")})
    with pytest.raises(ValueError, match="exact eligible catalog"):
        validate_profile(profile, "a" * 64, "b" * 64, "c" * 64, set())


def test_profile_fails_when_question_aggregates_or_identity_conflict():
    profile = _profile()
    profile["units"][0]["section_counts"] = {"vocabulary": 2}
    with pytest.raises(ValueError, match="aggregates disagree"):
        validate_profile(profile, "a" * 64, "b" * 64, "c" * 64, {("a" * 64, "unit-1")})
    duplicate = copy.deepcopy(_profile())
    duplicate["units"][0]["source_questions"].append(duplicate["units"][0]["source_questions"][0])
    duplicate["units"][0]["source_question_count"] = 3
    duplicate["source_question_links"] = 3
    with pytest.raises(ValueError, match="Invalid source question"):
        validate_profile(duplicate, "a" * 64, "b" * 64, "c" * 64, {("a" * 64, "unit-1")})
