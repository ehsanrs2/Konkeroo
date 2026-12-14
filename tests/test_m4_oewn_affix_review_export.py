"""Tests for disjoint complete private affix review export."""

import sqlite3

import pytest

from english_exam.m4_oewn_affix_review_export import build, remaining


def candidate(form, base, count, pos="verb"):
    return {
        "form": form,
        "base": base,
        "pattern_id": "test-pattern",
        "base_pos": pos,
        "derived_pos": "noun",
        "surface_count": count,
        "base_observed": False,
        "sense_edge_evidence": [],
        "base_direct_sense_ids": [],
        "derived_direct_sense_ids": ["synthetic"],
        "selected_sense_id": None,
    }


def test_remaining_excludes_only_exact_identity_and_keeps_priority():
    a = candidate("testing", "test", 4)
    b = candidate("testing", "test", 4, "noun")
    c = candidate("development", "develop", 10)
    packet = {**a, "form_contexts": []}
    first = {"review_packets": [packet]}
    parent = {"affix_candidates": [a, b, c], "review_packets": [packet]}
    assert remaining(parent, first) == [c, b]


def test_duplicate_candidates_and_mismatched_packets_rejected():
    a = candidate("testing", "test", 4)
    parent = {"affix_candidates": [a, a], "review_packets": [a]}
    with pytest.raises(ValueError, match="Duplicate"):
        remaining(parent, {"review_packets": [a]})
    parent["affix_candidates"] = [a]
    with pytest.raises(ValueError, match="packet mismatch"):
        remaining(parent, {"review_packets": []})
    bad = {**a, "surface_count": 8}
    parent["review_packets"] = [bad]
    with pytest.raises(ValueError, match="candidate mismatch"):
        remaining(parent, {"review_packets": [bad]})


def test_build_batches_all_candidates_and_preserves_context(monkeypatch):
    candidates = [candidate(f"word{i}", "base", i) for i in range(50)]
    prior = {"review_packets": [candidates[0]]}
    parent = {"affix_candidates": candidates, **prior}
    module = "english_exam.m4_oewn_affix_review_export"
    monkeypatch.setattr(
        module + ".contexts", lambda con, words: {w: [{"target_surface": w}] for w in words}
    )
    monkeypatch.setattr(module + ".sense_definitions", lambda con, c: {"synthetic": ["test"]})
    con = sqlite3.connect(":memory:")
    try:
        result = build(parent, prior, con, con)
    finally:
        con.close()
    assert result["counts"]["proposals"] == 49
    assert [len(b["review_packets"]) for b in result["batches"]] == [24, 24, 1]
    packets = [p for batch in result["batches"] for p in batch["review_packets"]]
    assert [p["surface_count"] for p in packets] == list(range(49, 0, -1))
    assert all(p["selected_sense_id"] is None for p in packets)
    assert all(p["form_contexts"][0]["target_surface"] == p["form"] for p in packets)
    assert result["rights_status"] == "UNVERIFIED"


def test_missing_context_or_definition_fails(monkeypatch):
    a = candidate("testing", "test", 4)
    parent = {"affix_candidates": [a], "review_packets": []}
    first = {"review_packets": []}
    module = "english_exam.m4_oewn_affix_review_export"
    monkeypatch.setattr(module + ".contexts", lambda con, words: {})
    monkeypatch.setattr(module + ".sense_definitions", lambda con, c: {"synthetic": ["test"]})
    con = sqlite3.connect(":memory:")
    try:
        with pytest.raises(ValueError, match="Missing derived"):
            build(parent, first, con, con)
        monkeypatch.setattr(module + ".sense_definitions", lambda con, c: {"synthetic": []})
        with pytest.raises(ValueError, match="Missing source"):
            build(parent, first, con, con)
    finally:
        con.close()
