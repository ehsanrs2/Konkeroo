"""Synthetic tests for routing and bounded morphology hypotheses."""

import sqlite3

from english_exam.m4_oewn_context_routing import (
    affix_candidates,
    contexts,
    flags_and_route,
    select_candidates,
    written_base,
)


def entry(lemma, pos, sense, kind="DIRECT", **evidence):
    return {
        "lemma": lemma,
        "normalized_pos": pos,
        "sense_ids": [sense],
        "evidence": [{"kind": kind, **evidence}],
    }


def row(word, entries, indices=(), category="unclassified", logical=False, count=1):
    return {
        "exam_surface_features": {
            "token": word,
            "count": count,
            "category": category,
            "logical_hint": logical,
        },
        "entries": entries,
        "affix_member": None,
        "derivation_edge_indices": list(indices),
    }


def direct(word, pos):
    return entry(word, pos, word + "%" + pos, exact_spelling=True)


def pattern(ident, affix, position):
    return {"id": ident, "affix": affix, "position": position, "members": []}


def edge(base, form, bp, dp):
    return {
        "source_lemma": base,
        "source_pos": bp,
        "source_sense_id": base + "%" + bp,
        "target_lemma": form,
        "target_pos": dp,
        "target_sense_id": form + "%" + dp,
    }


def test_grammar_collision_is_flagged_not_discarded():
    r = row(
        "its",
        [entry("IT", "noun", "it%1", "REGULAR_HYPOTHESIS", base="it")],
        category="function_candidate",
    )
    result = flags_and_route(r)
    assert set(result["routes"]) == {"GRAMMAR_REVIEW", "CONTEXT_REVIEW", "INFLECTION_REVIEW"}
    assert "REGULAR_BASE_SPELLING_MISMATCH" in result["flags"]
    assert result["selected_sense_id"] is None
    assert len(r["entries"]) == 1


def test_source_gap_and_logic_routes_coexist():
    r = row("although", [], category="logical_candidate", logical=True)
    assert flags_and_route(r)["routes"] == ["LOGIC_REVIEW", "SOURCE_GAP_REVIEW"]


def test_exact_and_casefold_only_entries_remain_separate():
    r = row(
        "be",
        [
            direct("be", "verb"),
            entry("Be", "noun", "metal%1", exact_spelling=False),
        ],
        category="function_candidate",
    )
    result = flags_and_route(r)
    assert "CASEFOLD_COLLISION_POSSIBLE" in result["flags"]
    assert "MULTIPLE_ENTRIES" in result["flags"]
    assert "GRAMMAR_REVIEW" in result["routes"]


def test_spelling_hypotheses_are_bounded():
    assert written_base("scalable", "scale", "able", "suffix") == "scal"
    assert written_base("happiness", "happy", "ness", "suffix") == "happi"
    assert written_base("incorrect", "correct", "in", "prefix") == "correct"
    assert written_base("insect", "sect", "un", "prefix") is None
    assert written_base("ITs", "IT", "s", "suffix") is None


def test_edge_and_prefix_spelling_are_separate():
    data = {
        "rows": [
            row("disruptive", [direct("disruptive", "adjective")], [0, 1], count=2),
            row("disrupt", [direct("disrupt", "verb")]),
            row("correct", [direct("correct", "adjective")]),
            row("incorrect", [direct("incorrect", "adjective")]),
            row("criticize", [direct("criticize", "verb")], [2]),
            row("critic", [direct("critic", "noun")]),
            row("inventive", [direct("inventive", "adjective")]),
            row("invent", [direct("invent", "verb")]),
        ],
        "derivation_edges": [
            edge("disrupt", "disruptive", "verb", "adjective"),
            edge("disruptive", "disrupt", "adjective", "verb"),
            edge("critic", "criticize", "noun", "verb"),
        ],
    }
    profile = {
        "patterns": [
            pattern("ive-property", "ive", "suffix"),
            pattern("in-negative", "in", "prefix"),
        ]
    }
    results = {r["form"]: r for r in affix_candidates(data, profile)}
    assert set(results) == {"disruptive", "incorrect", "criticize"}
    assert results["incorrect"]["evidence_kind"] == "OBSERVED_SPELLING_POS"
    assert results["incorrect"]["sense_edge_evidence"] == []
    assert results["incorrect"]["base_direct_sense_ids"] == ["correct%adjective"]
    assert results["disruptive"]["evidence_kind"] == "OEWN_SENSE_EDGE"
    assert len(results["disruptive"]["sense_edge_evidence"]) == 2
    assert results["criticize"]["pattern_id"] == "ize-proposal"
    assert all(r["selected_sense_id"] is None for r in results.values())


def test_existing_profile_member_not_proposed_again():
    p = pattern("ive-property", "ive", "suffix")
    p.update({"meaning_en": "associated with", "meaning_fa": "مرتبط"})
    p["members"] = [
        {"form": "disruptive", "base": "disrupt", "written_base": "disrupt"}
    ]
    data = {
        "rows": [row("disruptive", [direct("disruptive", "adjective")], [0])],
        "derivation_edges": [edge("disrupt", "disruptive", "verb", "adjective")],
    }
    assert affix_candidates(data, {"patterns": [p]}) == []


def test_sampling_retains_explicit_proposals():
    def candidate(form, count):
        return {
            "pattern_id": "ive-property",
            "evidence_kind": "OEWN_SENSE_EDGE",
            "form": form,
            "base": form[:-3],
            "surface_count": count,
        }

    items = [candidate("disruptive", 1), candidate("inventive", 8)]
    assert select_candidates(items) == [items[1], items[0]]


def test_contexts_preserve_case_and_ignore_unreviewed_stems():
    con = sqlite3.connect(":memory:")
    con.executescript(
        """
        CREATE TABLE exam_question(year, question_number, section, stem, content_review_status);
        CREATE TABLE exam_option(year, question_number, body, position);
        CREATE TABLE exam_passage(year, passage_id, kind, body);
        INSERT INTO exam_question VALUES
            (1405, 1, 'reading', 'Incorrect answers matter.', 'OWNER_CONFIRMED_TRANSCRIPTION'),
            (1405, 2, 'reading', 'Incorrect draft.', 'UNREVIEWED');
        INSERT INTO exam_option VALUES (1405, 1, 'incorrect', 2);
        INSERT INTO exam_passage VALUES (1405, 'p1', 'reading', 'The answer is incorrect.');
        """
    )
    result = contexts(con, {"incorrect"})
    con.close()
    assert len(result["incorrect"]) == 3
    assert result["incorrect"][0]["target_surface"] == "Incorrect"
    for context in result["incorrect"]:
        offset = context["target_offset_in_excerpt"]
        assert context["excerpt"][offset : offset + 9].lower() == "incorrect"
