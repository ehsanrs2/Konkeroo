"""Synthetic evidence tests: no semantic or affix inference."""

import sqlite3

import pytest

from english_exam.m4_oewn_derivation import affix_members, build, derivations, sample_rows


@pytest.fixture
def database():
    con = sqlite3.connect(":memory:")
    con.executescript(
        """
        CREATE TABLE lexical_entry(entry_id TEXT, lemma TEXT, normalized_pos TEXT);
        CREATE TABLE sense(sense_id TEXT, entry_id TEXT);
        CREATE TABLE sense_relation(
            source_sense_id TEXT, target_sense_id TEXT, ordinal INTEGER, relation TEXT
        );
        INSERT INTO lexical_entry VALUES ('e1','build','verb'), ('e2','builder','noun'),
            ('e3','rebuild','verb'), ('e4','building','noun'), ('e5','other','noun');
        INSERT INTO sense VALUES ('s1','e1'), ('s2','e2'), ('s3','e3'), ('s4','e4'), ('s5','e5');
        INSERT INTO sense_relation VALUES ('s1','s2',0,'derivation'),
            ('s3','s1',0,'derivation'), ('s2','s4',0,'derivation'),
            ('s4','s5',0,'derivation'), ('s1','s5',0,'antonym');
        """
    )
    yield con
    con.close()


def row(word, count, sense=None, evidence="DIRECT", status="NONKID_SURFACE_MATCH"):
    entries = []
    if sense:
        entries.append({"sense_ids": [sense], "evidence": [{"kind": evidence}]})
    return {
        "exam_surface_features": {"token": word, "count": count},
        "entries": entries,
        "selected_sense_id": None,
        "status": status,
    }


def profile():
    return {
        "patterns": [
            {
                "id": "prefix-re",
                "affix": "re",
                "position": "prefix",
                "meaning_en": "again",
                "meaning_fa": "دوباره",
                "members": [
                    {
                        "form": "rebuild",
                        "base": "build",
                        "written_base": "build",
                        "surface_count": 2,
                        "base_observed": True,
                    }
                ],
            }
        ]
    }


def test_one_hop_edges_preserve_direction(database):
    edges, incident = derivations(database, {"s1"})
    assert [(e["source_sense_id"], e["target_sense_id"]) for e in edges] == [
        ("s1", "s2"),
        ("s3", "s1"),
    ]
    assert incident == {"s1": [0, 1]}


def test_build_separates_hypotheses_and_affix_members(database):
    coverage = {
        "rows": [
            row("build", 4, "s1"),
            row("rebuild", 2, "s3", "REGULAR_HYPOTHESIS"),
            row("building", 3, "s4", "REGULAR_HYPOTHESIS"),
            row("unlisted", 1),
        ]
    }
    result = build(database, coverage, profile())
    assert result["counts"]["surface_occurrences"] == 10
    assert result["counts"]["unique_seed_senses"] == 1
    assert result["counts"]["unique_directed_derivation_edges"] == 2
    assert result["counts"]["types_with_derivation_edges"] == 1
    assert result["counts"]["types_with_affix_profile_member"] == 1
    assert result["rows"][1]["affix_member"]["affix_span"] == [0, 2]
    assert result["rows"][1]["derivation_edge_indices"] == []
    assert result["rows"][2]["affix_member"] is None
    assert all(r["selected_sense_id"] is None for r in result["rows"])
    assert result["rights_status"] == "UNVERIFIED"


def test_rejects_bad_profile_member():
    bad = profile()
    bad["patterns"][0]["members"][0]["written_base"] = "wrong"
    with pytest.raises(ValueError, match="affix member"):
        affix_members(bad)


def test_sampling_is_deterministic_disjoint_and_frequency_aware():
    rows = [row(f"word{i}", i) for i in range(10)]
    first = sample_rows(rows, 2)
    assert first == sample_rows(list(reversed(rows)), 2)
    assert len(first) == 4
    words = [item["row"]["exam_surface_features"]["token"] for item in first]
    assert words[:2] == ["word9", "word8"]
    assert len(set(words)) == 4


def test_rejects_inconsistent_affix_count(database):
    coverage = {"rows": [row("build", 4, "s1"), row("rebuild", 3, "s3")]}
    with pytest.raises(ValueError, match="corpus mismatch"):
        build(database, coverage, profile())
