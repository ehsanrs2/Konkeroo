import hashlib
import json
import sqlite3

import pytest
import test_m4_lexical_profile

from english_exam.m4_lexical_profile import lexical_profile
from english_exam.m4_unit_lexical_profile import main, unit_profile

content = test_m4_lexical_profile.content
R, A = test_m4_lexical_profile.R, test_m4_lexical_profile.A


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _prepare(path):
    test_m4_lexical_profile._prepare(path)
    con = sqlite3.connect(path)
    try:
        with con:
            con.executescript("""
                ALTER TABLE sense_review_cluster ADD COLUMN source_anchored_question_count INTEGER;
                UPDATE sense_review_cluster SET source_anchored_question_count=2;
                CREATE TABLE learning_unit_prompt AS
                    SELECT *, 'Synthetic private prompt' AS prompt FROM learning_unit;
                INSERT INTO learning_unit VALUES ('a', '8', 'k', '8', 'PRIVATE_PILOT_ONLY',
                    'MEANING_RECALL');
                INSERT INTO concept_cluster_member SELECT 'k', '8', audit_sha256, '8'
                    FROM concept_cluster_member WHERE concept_id='3';
                INSERT INTO sense_review_mapping SELECT prior_audit_sha256, '8', review_sha256, '8'
                    FROM sense_review_mapping WHERE cluster_id='3';
                INSERT INTO sense_review_cluster SELECT review_sha256, '8', 'vocabulary',
                    'unseen', 0 FROM sense_review_cluster WHERE cluster_id='3';
                INSERT INTO learning_unit_prompt SELECT *, 'Another private prompt'
                    FROM learning_unit WHERE unit_id='8';
                """)
    finally:
        con.close()
    return _pins(path)


def _pins(path):
    pin = _digest(path)
    source = lexical_profile(path, pin, R, A)
    data = json.dumps(source, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
    return pin, hashlib.sha256(data.encode("utf-8")).hexdigest()


def test_exact_candidates_and_missing_reasons(content):
    pin, lexical_pin = _prepare(content)
    result = unit_profile(content, pin, R, A, lexical_pin)
    assert result["eligible_units"] == 7
    assert result["matched_surface_types"] == 1
    assert result["status_counts"] == {
        "ambiguous_or_unlinked": 3,
        "exact_label_candidate": 1,
        "non_surface_label": 1,
        "outside_scope": 1,
        "unobserved_surface": 1,
    }
    rows = {row["unit_id"]: row for row in result["units"]}
    assert "5" not in rows
    row = rows["3"]
    assert row["surface_features"]["token"] == "water"
    assert row["cluster_id"] == "3"
    assert row["source_count"] == 2
    assert row["prompt_sha256"] == hashlib.sha256(b"Synthetic private prompt").hexdigest()
    for key in ("1", "2", "4", "6", "7", "8"):
        assert rows[key]["surface_features"] is None
    assert "Synthetic private prompt" not in json.dumps(result)
    assert _digest(content) == pin


@pytest.mark.parametrize(
    "change",
    [
        "UPDATE learning_unit_prompt SET review_eligibility='PRIVATE_PILOT_ONLY' WHERE unit_id='5'",
        "INSERT INTO learning_unit_prompt SELECT * FROM learning_unit_prompt WHERE unit_id='3'",
        "UPDATE sense_review_cluster SET source_anchored_question_count=-1 WHERE cluster_id='3'",
        "UPDATE learning_unit_prompt SET prompt='' WHERE unit_id='3'",
    ],
)
def test_invalid_eligible_mapping_or_metadata(content, change):
    _prepare(content)
    con = sqlite3.connect(content)
    try:
        with con:
            con.execute(change)
    finally:
        con.close()
    pin, lexical_pin = _pins(content)
    with pytest.raises(ValueError):
        unit_profile(content, pin, R, A, lexical_pin)


def test_wrong_lexical_pin(content):
    pin, _ = _prepare(content)
    with pytest.raises(ValueError, match="Lexical profile digest"):
        unit_profile(content, pin, R, A, "f" * 64)


def test_private_cli_reproducible_and_exclusive(content, tmp_path, capsys):
    pin, lexical_pin = _prepare(content)
    args = [
        "--content",
        str(content),
        "--content-sha256",
        pin,
        "--review-sha256",
        R,
        "--audit-sha256",
        A,
        "--lexical-profile-sha256",
        lexical_pin,
        "--output",
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(content)]) == 1
    assert _digest(content) == pin
    args[args.index("--lexical-profile-sha256") + 1] = "f" * 64
    missing = tmp_path / "missing.json"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()
    output = capsys.readouterr()
    assert "water" not in output.out
    assert str(content) not in output.err
