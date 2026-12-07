import hashlib
import json
import sqlite3

import pytest

from english_exam import m4_supplemental_overlap as overlap
from english_exam.m4_unit_lexical_profile import _json_bytes


def _write(path, value):
    path.write_bytes(_json_bytes(value))
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def artifacts(tmp_path, monkeypatch):
    content = tmp_path / "content.db"
    con = sqlite3.connect(content)
    try:
        with con:
            con.executescript("""
                CREATE TABLE learning_unit (artifact_sha256 TEXT, unit_id TEXT,
                    knowledge_sha256 TEXT, concept_id TEXT, review_eligibility TEXT);
                INSERT INTO learning_unit VALUES
                    ('a','u','k','c','PRIVATE_PILOT_ONLY'),
                    ('a','v','k','d','PRIVATE_PILOT_ONLY'),
                    ('a','w','k','e','PRIVATE_PILOT_ONLY'),
                    ('a','x','k','f','REVIEW_REQUIRED');
                CREATE TABLE learning_unit_prompt AS
                    SELECT *, 'MEANING_RECALL' AS unit_type, unit_id AS prompt FROM learning_unit;
                CREATE TABLE concept_cluster_member (knowledge_sha256 TEXT, concept_id TEXT,
                    audit_sha256 TEXT, cluster_id TEXT);
                INSERT INTO concept_cluster_member VALUES
                    ('k','c','audit','prior1'), ('k','d','audit','prior2'),
                    ('k','e','audit','prior3'), ('k','f','audit','prior4');
                CREATE TABLE sense_review_mapping (prior_audit_sha256 TEXT, prior_cluster_id TEXT,
                    review_sha256 TEXT, cluster_id TEXT);
                INSERT INTO sense_review_mapping VALUES
                    ('audit','prior1','review','c1'), ('audit','prior2','review','c2'),
                    ('audit','prior3','review','c3'), ('audit','prior4','review','c4');
                CREATE TABLE sense_review_cluster (review_sha256 TEXT, cluster_id TEXT,
                    kind TEXT, label_en TEXT);
                INSERT INTO sense_review_cluster VALUES
                    ('review','c1','vocabulary','refill'),
                    ('review','c2','vocabulary','repaint'),
                    ('review','c3','vocabulary','refill'),
                    ('review','c4','vocabulary','rebuild');
                """)
    finally:
        con.close()
    pin = hashlib.sha256(content.read_bytes()).hexdigest()
    rows = []
    for unit, cluster, status in (
        ("u", "c1", "ambiguous_or_unlinked"),
        ("v", "c2", "exact_label_candidate"),
        ("w", "c3", "ambiguous_or_unlinked"),
    ):
        rows.append(
            {
                "artifact_sha256": "a",
                "unit_id": unit,
                "cluster_id": cluster,
                "kind": "vocabulary",
                "unit_type": "MEANING_RECALL",
                "source_count": 1,
                "prompt_sha256": hashlib.sha256(unit.encode()).hexdigest(),
                "status": status,
                "surface_features": (
                    {
                        "token": "repaint",
                        "category": "content_candidate",
                        "candidate_clusters": ["c2"],
                    }
                    if unit == "v"
                    else None
                ),
            }
        )
    units = {
        "version": "unit-lexical-candidates-v1",
        "snapshot_sha256": pin,
        "eligible_units": 3,
        "status_counts": {"ambiguous_or_unlinked": 2, "exact_label_candidate": 1},
        "units": rows,
    }
    unit_pin = hashlib.sha256(_json_bytes(units)).hexdigest()
    bank = {
        "version": "context-lesson-bank-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "snapshot_sha256": pin,
        "unit_profile_sha256": unit_pin,
        "eligible_units": 3,
        "lesson_count": 1,
        "lessons": [
            {
                **rows[1],
                "target": "repaint",
                "origin": "AUTHORED_PROVISIONAL",
            }
        ],
    }
    surface = {
        "tokens": [
            {"token": "refill", "count": 3, "year_range": 2, "role_counts": {"cloze:option": 3}},
            {"token": "repaint", "count": 2, "year_range": 1, "role_counts": {"reading:stem": 2}},
            {
                "token": "rebuild",
                "count": 1,
                "year_range": 1,
                "role_counts": {"reading:passage": 1},
            },
        ]
    }
    monkeypatch.setattr(overlap, "unit_profile", lambda *args: units)
    monkeypatch.setattr(overlap, "profile", lambda *args: surface)
    source = {
        "version": "supplemental-headwords-v1",
        "source_id": "synthetic",
        "revision": "1",
        "rights_status": "UNVERIFIED",
        "headwords": ["Refill", "repaint", "rebuild", "rewrite"],
    }
    bp, sp = tmp_path / "bank.json", tmp_path / "source.json"
    return (
        content,
        pin,
        "review",
        "audit",
        "lex",
        unit_pin,
        bp,
        _write(bp, bank),
        sp,
        _write(sp, source),
    )


def test_pinned_aggregate_counts_and_gate_exclusion(artifacts):
    result = overlap.audit(*artifacts)
    counts = result["counts"]
    assert counts == {
        "headwords": 4,
        "observed": 3,
        "unobserved": 1,
        "occurrences": 6,
        "multiple_years": 1,
        "role_overlap": {"stem": 1, "option": 1, "passage": 1},
        "eligible_labels": 2,
        "eligible_revisions": 3,
        "multiple_cluster_labels": 1,
        "exact_candidate_labels": 1,
        "existing_bank_targets": 1,
        "observed_and_eligible": 2,
        "observed_and_eligible_outside_bank": 1,
        "observed_without_eligible_label": 1,
        "eligible_without_observation": 0,
        "neither": 1,
    }
    assert result["status"] == "DESCRIPTIVE_ONLY"
    assert "refill" not in json.dumps(result)
    assert result == overlap.audit(*artifacts)


@pytest.mark.parametrize("words", [["A", "a"], ["two words"], ["word!"], [], [1]])
def test_invalid_headword_inventory(artifacts, words):
    source = json.loads(artifacts[-2].read_bytes())
    source["headwords"] = words
    pin = _write(artifacts[-2], source)
    with pytest.raises((ValueError, TypeError)):
        overlap.audit(*artifacts[:-1], pin)


def test_pin_and_mapping_rejection(artifacts):
    with pytest.raises(ValueError, match="digest"):
        overlap.audit(*artifacts[:-1], "wrong")
    with pytest.raises(ValueError, match="digest"):
        overlap.audit(*artifacts[:5], "wrong", *artifacts[6:])
    with pytest.raises(ValueError, match="mapping"):
        overlap.audit(*artifacts[:2], "wrong", *artifacts[3:])


def test_unobserved_eligible_label_and_role_overlap():
    result = overlap._counts(
        {"refill", "repaint"},
        {
            "refill": {
                "count": 2,
                "year_range": 1,
                "role_counts": {"cloze:option": 1, "reading:stem": 1},
            }
        },
        {"repaint": [("a", "u", "c", "unobserved_surface")]},
        {},
    )
    assert result["eligible_without_observation"] == 1
    assert result["role_overlap"] == {"stem": 1, "option": 1, "passage": 0}
    assert result["neither"] == 0


def test_cli_exclusive_and_private(artifacts, tmp_path, capsys):
    argv = []
    for name, value in zip(
        (
            "content",
            "content-sha256",
            "review-sha256",
            "audit-sha256",
            "lexical-profile-sha256",
            "unit-profile-sha256",
            "bank",
            "bank-sha256",
            "source",
            "source-sha256",
        ),
        artifacts,
        strict=True,
    ):
        argv.extend([f"--{name}", str(value)])
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert overlap.main([*argv, "--output", str(first)]) == 0
    assert overlap.main([*argv, "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert overlap.main([*argv, "--output", str(first)]) == 1
    captured = capsys.readouterr()
    assert "refill" not in captured.out
    assert str(tmp_path) not in captured.err
