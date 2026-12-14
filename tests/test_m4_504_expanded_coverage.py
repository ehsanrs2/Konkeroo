"""Synthetic aggregate-only supplemental overlap checks."""

import pytest

from english_exam.m4_504_expanded_coverage import base_links, build, headwords


def entry(lemma, kind, **evidence):
    return {"lemma": lemma, "evidence": [{"kind": kind, **evidence}]}


def row(word, count, entries=(), nonkid=False):
    return {
        "exam_surface_features": {"token": word, "count": count},
        "entries": list(entries),
        "nonkid_surface_ranks": [1] if nonkid else [],
    }


def test_casefold_and_mismatched_regular_base_are_not_promoted():
    item = row(
        "shapes",
        2,
        [
            entry("shape", "OEWN_FORM", exact_spelling=False),
            entry("shape", "REGULAR_HYPOTHESIS", base="shap"),
            entry("SHAPE", "REGULAR_HYPOTHESIS", base="shape"),
        ],
    )
    assert base_links(item, {"shape"}) == (set(), set())


def test_disjoint_surface_and_base_partitions_with_nonexclusive_membership():
    rows = [
        row("shape", 5, [entry("shape", "DIRECT")], nonkid=True),
        row("shaped", 3, [entry("shape", "OEWN_FORM", exact_spelling=True)]),
        row("written", 4, [entry("write", "OEWN_FORM", exact_spelling=True)], nonkid=True),
        row("testing", 2, [entry("test", "REGULAR_HYPOTHESIS", base="test")]),
        row("nothing", 7),
    ]
    words = {"shape", "write", "test", "absent"}
    ledger = {
        "reviews": [{"identity": ["shape", "write"]}],
        "lesson_drafts": [{"headword": "shape"}],
    }
    result = build(
        words,
        {"rows": rows},
        {"rows": [{"word": "shape", "rank": 1}]},
        ledger,
        {"lessons": [{"target": "shape"}]},
    )
    assert result["headword_partitions"] == {
        "exact_observed": 1,
        "additional_attested_base_candidates": 1,
        "additional_regular_base_hypotheses": 1,
        "without_observed_or_form_link": 1,
    }
    assert result["exam_surface_partitions"] == {
        "EXACT_504_SURFACE": {"types": 1, "occurrences": 5},
        "ATTESTED_504_FORM_CANDIDATE": {"types": 2, "occurrences": 7},
        "REGULAR_504_HYPOTHESIS": {"types": 1, "occurrences": 2},
        "NO_504_LINK": {"types": 1, "occurrences": 7},
    }
    assert result["exam_surface_partitions_also_nonkid_exact"]["ATTESTED_504_FORM_CANDIDATE"] == {
        "types": 1,
        "occurrences": 4,
    }
    assert result["headword_membership_counts"]["affix_lesson_target_outside_r1_bank"] == 0
    assert result["rights_status"] == "UNVERIFIED"
    assert "shape" not in str(result)


def test_same_base_attested_and_hypothesis_counted_once():
    rows = [
        row("written", 3, [entry("write", "OEWN_FORM", exact_spelling=True)]),
        row("writing", 4, [entry("write", "REGULAR_HYPOTHESIS", base="write")]),
    ]
    result = build(
        {"write"},
        {"rows": rows},
        {"rows": []},
        {"reviews": [], "lesson_drafts": []},
        {"lessons": []},
    )
    assert result["headword_partitions"]["additional_attested_base_candidates"] == 1
    assert result["headword_partitions"]["additional_regular_base_hypotheses"] == 0


def test_reject_incomplete_book():
    with pytest.raises(ValueError, match="Unexpected 504 inventory"):
        headwords({"version": "1.0", "words": []})
