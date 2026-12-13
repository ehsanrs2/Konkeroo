"""Synthetic coverage accounting; no acceptance or frequency aggregation."""

from copy import deepcopy

import pytest

from english_exam.m4_oewn_exam_surface import build, ranks_by_word


def _entry(lemma, kind, pos="verb"):
    return {
        "entry_id": lemma + ":" + pos,
        "lemma": lemma,
        "source_pos": {"verb": "v", "noun": "n", "adjective": "a"}[pos],
        "normalized_pos": pos,
        "evidence": [{"kind": kind}],
        "senses": [{"sense_id": lemma + "%synthetic"}],
    }


class SyntheticLookup:
    def candidates(self, word):
        return {
            "made": [_entry("make", "OEWN_FORM"), _entry("made", "DIRECT", "adjective")],
            "tries": [_entry("try", "REGULAR_HYPOTHESIS")],
            "make": [_entry("make", "DIRECT")],
            "unlisted": [_entry("unlisted", "DIRECT", "adjective")],
            "other": [],
        }[word]


def test_coverage_keeps_types_occurrences_and_evidence_separate():
    words = ["made", "tries", "make", "unlisted", "other"]
    lexical = {
        "tokens": [
            {"token": word, "count": i, "category": "unclassified"}
            for i, word in enumerate(words, 1)
        ]
    }
    nonkid = {"rows": [{"word": "make", "rank": 1}, {"word": "try", "rank": 2}]}
    original = deepcopy(lexical)
    result = build(SyntheticLookup(), lexical, nonkid)
    assert lexical == original
    counts = result["counts"]
    assert counts["types"] == 5
    assert counts["occurrences"] == 15
    assert counts["outside_nonkid_types"] == 4
    assert counts["outside_nonkid_occurrences"] == 12
    assert counts["multiple_entry_candidate_types"] == 1
    assert counts["DIRECT_types"] == 3
    assert counts["OEWN_FORM_types"] == 1
    assert counts["REGULAR_HYPOTHESIS_types"] == 1
    assert [row["status"] for row in result["rows"]] == [
        "NONKID_BASE_OEWN_FORM_CANDIDATE",
        "NONKID_BASE_REGULAR_HYPOTHESIS",
        "NONKID_SURFACE_MATCH",
        "OEWN_CANDIDATES_NO_NONKID_FORM_LINK",
        "NO_OEWN_OR_NONKID_CANDIDATES",
    ]
    assert result["rows"][0]["nonkid_form_base_ranks"] == [1]
    assert len(result["rows"][0]["entries"]) == 2
    assert result["rows"][1]["nonkid_hypothesis_base_ranks"] == [2]
    assert all(row["selected_sense_id"] is None for row in result["rows"])
    assert result["rights_status"] == "UNVERIFIED"


def test_surface_membership_does_not_discard_form_links():
    result = build(
        SyntheticLookup(),
        {"tokens": [{"token": "made", "count": 1}]},
        {"rows": [{"word": "made", "rank": 1}, {"word": "make", "rank": 2}]},
    )
    row = result["rows"][0]
    assert row["status"] == "NONKID_SURFACE_MATCH"
    assert row["nonkid_form_base_ranks"] == [2]


def test_normalized_rank_collisions_preserved():
    assert ranks_by_word(
        {"rows": [{"word": "One’s", "rank": 1}, {"word": "one's", "rank": 2}]}
    ) == {"one's": [1, 2]}


def test_duplicate_exam_surface_rejected():
    feature = {"token": "make", "count": 1}
    with pytest.raises(ValueError, match="Duplicate"):
        build(SyntheticLookup(), {"tokens": [feature, feature]}, {"rows": []})
