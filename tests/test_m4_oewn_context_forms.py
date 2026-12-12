"""Synthetic tests: candidate generation must not imply semantic equivalence."""

import json
import sqlite3

import pytest

from english_exam.m4_oewn_context_forms import (
    Lookup,
    build,
    context_candidates,
    phrase_keys,
    phrase_windows,
    regular_candidates,
)


@pytest.fixture
def lookup():
    con = sqlite3.connect(":memory:")
    con.executescript(
        """
        CREATE TABLE lemma (lemma TEXT, lookup_key TEXT);
        CREATE TABLE lexical_entry (
            entry_id TEXT, lemma TEXT, normalized_pos TEXT, source_pos TEXT
        );
        CREATE TABLE lexical_form (entry_id TEXT, ordinal INTEGER, form TEXT);
        CREATE TABLE sense (sense_id TEXT, entry_id TEXT, synset_id TEXT);
        CREATE TABLE synset (synset_id TEXT, raw_json TEXT);
        """
    )
    for entry, lemma, pos, source_pos in (
        ("a", "bound", "adjective", "a"),
        ("b", "bind", "verb", "v"),
        ("c", "try", "verb", "v"),
        ("d", "make one's way", "verb", "v"),
        ("e", "take place", "verb", "v"),
        ("f", "walk", "verb", "v"),
        ("g", "walk", "noun", "n"),
        ("h", "Bind", "noun", "n-1"),
    ):
        con.execute("INSERT INTO lemma VALUES (?, ?)", (lemma, lemma.casefold()))
        con.execute(
            "INSERT INTO lexical_entry VALUES (?, ?, ?, ?)",
            (entry, lemma, pos, source_pos),
        )
        con.execute("INSERT INTO sense VALUES (?, ?, ?)", (entry + "s", entry, entry + "y"))
        con.execute(
            "INSERT INTO synset VALUES (?, ?)",
            (entry + "y", json.dumps({"definition": ["synthetic definition"]})),
        )
    # In the source the exact lemma is unique; avoid artificial duplicate rows.
    con.execute("DELETE FROM lemma WHERE rowid NOT IN (SELECT MIN(rowid) FROM lemma GROUP BY lemma)")
    con.execute("INSERT INTO lexical_form VALUES ('b', 0, 'bound')")
    yield Lookup(con)
    con.close()


def test_direct_and_irregular_forms_coexist(lookup):
    rows = {r["entry_id"]: r for r in lookup.candidates("bound")}
    assert set(rows) == {"a", "b"}
    assert rows["a"]["evidence"] == [{"kind": "DIRECT", "exact_spelling": True}]
    assert rows["b"]["evidence"] == [
        {"kind": "OEWN_FORM", "source_form": "bound", "exact_spelling": True}
    ]
    assert rows["b"]["senses"][0]["sense_id"] == "bs"


def test_regular_reversal_keeps_dictionary_pos(lookup):
    rows = lookup.candidates("tried")
    assert [r["lemma"] for r in rows] == ["try"]
    assert rows[0]["evidence"] == [
        {"kind": "REGULAR_HYPOTHESIS", "base": "try", "rule": "ied_to_y"}
    ]
    assert {r["normalized_pos"] for r in lookup.candidates("walks")} == {"verb", "noun"}
    assert [r["normalized_pos"] for r in lookup.candidates("walked")] == ["verb"]


def test_casefold_does_not_merge_source_entries(lookup):
    rows = {r["entry_id"]: r for r in lookup.candidates("bind")}
    assert rows["b"]["evidence"][0]["exact_spelling"] is True
    assert rows["h"]["evidence"][0]["exact_spelling"] is False
    assert rows["h"]["source_pos"] == "n-1"


def test_no_dictionary_match_stays_empty(lookup):
    assert lookup.candidates("zzzxxying") == []
    assert regular_candidates("a-b") == []
    assert ("stop", "verb", "ed_undouble") in regular_candidates("stopped")
    assert ("lie", "verb", "ying_to_ie") in regular_candidates("lying")


def test_windows_respect_offset_and_punctuation():
    text = "They walked. We take place names seriously."
    offset = text.index("take")
    windows = phrase_windows(text, offset)
    assert (offset, offset + len("take place"), "take place") in windows
    assert all("walked" not in phrase for _, _, phrase in windows)
    with pytest.raises(ValueError, match="offset"):
        phrase_windows(text, offset + 1)


def test_phrase_template_and_source_span(lookup):
    text = "They made their way home."
    result = context_candidates(
        lookup,
        {
            "excerpt": text,
            "target_offset_in_excerpt": text.index("made"),
            "source_ref": {"year": 1400, "role": "passage"},
        },
        "made",
    )
    matches = [r for r in result["phrases"] if r["evidence"] == "TEMPLATE"]
    assert len(matches) == 1
    match = matches[0]
    assert match["surface"] == "made their way"
    assert text[match["start"] : match["end"]] == match["surface"]
    assert match["entries"][0]["entry_id"] == "d"
    assert match["selected_sense_id"] is None
    assert result["selected_sense_id"] is None


def test_template_without_dictionary_entry_is_not_lost(lookup):
    text = "Make sure the door is shut."
    result = context_candidates(
        lookup,
        {"excerpt": text, "target_offset_in_excerpt": 0, "source_ref": {}},
        "make",
    )
    assert result["phrases"][0]["lookup"] == "make sure"
    assert result["phrases"][0]["entries"] == []
    assert phrase_keys("make a way") == [("make a way", "EXACT_WINDOW")]


def test_wrong_target_rejected(lookup):
    with pytest.raises(ValueError, match="target"):
        context_candidates(
            lookup,
            {"excerpt": "Try again.", "target_offset_in_excerpt": 0, "source_ref": {}},
            "bound",
        )


def test_build_keeps_unreviewed_status(lookup):
    packet = {
        "evidence": {"word": "bound"},
        "exam_contexts": {
            "stem": [
                {"excerpt": "They bound it.", "target_offset_in_excerpt": 5, "source_ref": {}}
            ]
        },
    }
    packets = {"version": "lexical-review-packets-r1", "review_packets": [packet]}
    result = build(lookup.con, packets)
    assert result["counts"]["packets"] == result["counts"]["contexts"] == 1
    assert result["counts"]["DIRECT_rows"] == result["counts"]["OEWN_FORM_rows"] == 1
    assert result["rows"][0]["selected_sense_id"] is None
    assert result["rights_status"] == "UNVERIFIED"
    packets["review_packets"].append(packet)
    with pytest.raises(ValueError, match="Repeated"):
        build(lookup.con, packets)
