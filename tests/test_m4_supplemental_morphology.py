import hashlib
import json
import stat

import pytest

from english_exam.m4_supplemental_morphology import main, sidecar
from english_exam.m4_unit_lexical_profile import _json_bytes


def _write(path, value):
    path.write_bytes(_json_bytes(value))
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def inputs(tmp_path):
    catalog = {
        "version": "supplemental-sense-catalog-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "snapshot_sha256": "snapshot",
        "sense_count": 3,
        "senses": [
            {"sense_id": "rebuild-verb", "headword": "rebuild", "pos": "Verb"},
            {"sense_id": "readable-adj", "headword": "readable", "pos": "Adjective"},
            {"sense_id": "repaint-verb", "headword": "repaint", "pos": "Verb"},
        ],
    }
    profile = {
        "version": "affix-candidates-v1",
        "profile_sha256": "lexical-profile-pin",
        "snapshot_sha256": "snapshot",
        "pattern_count": 2,
        "patterns": [
            {
                "id": "prefix-re",
                "position": "prefix",
                "affix": "re",
                "meaning_en": "again",
                "meaning_fa": "دوباره",
                "members": [
                    {
                        "form": "rebuild",
                        "base": "build",
                        "written_base": "build",
                        "review_note": "Reviewed transparent prefix relation.",
                        "base_observed": True,
                        "surface_count": 4,
                    }
                ],
            },
            {
                "id": "suffix-able",
                "position": "suffix",
                "affix": "able",
                "meaning_en": "capable of",
                "meaning_fa": "قابلِ",
                "members": [
                    {
                        "form": "readable",
                        "base": "read",
                        "written_base": "read",
                        "review_note": "Reviewed suffix relation.",
                        "base_observed": True,
                        "surface_count": 2,
                    }
                ],
            },
        ],
    }
    cpath, ppath, rpath = (
        tmp_path / "catalog.json",
        tmp_path / "affix.json",
        tmp_path / "review.json",
    )
    cpin = _write(cpath, catalog)
    ppin = _write(ppath, profile)
    review = {
        "version": "supplemental-morphology-review-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "catalog_sha256": cpin,
        "affix_profile_sha256": ppin,
        "entries": [
            {
                "sense_id": "rebuild-verb",
                "status": "reviewed_step",
                "pattern_id": "prefix-re",
                "base_pos": "Verb",
                "derived_pos": "Verb",
                "base_meaning_fa": "ساختن",
                "review_note": "Meaning and derivational relation checked.",
            },
            {
                "sense_id": "readable-adj",
                "status": "reviewed_step",
                "pattern_id": "suffix-able",
                "base_pos": "Verb",
                "derived_pos": "Adjective",
                "base_meaning_fa": "خواندن",
                "review_note": "Meaning and derivational relation checked.",
            },
            {
                "sense_id": "repaint-verb",
                "status": "unresolved",
                "reason": "NOT_REVIEWED",
            },
        ],
    }
    rpin = _write(rpath, review)
    return cpath, cpin, ppath, ppin, rpath, rpin


def test_prefix_suffix_and_unresolved_are_explicit(inputs):
    result = sidecar(*inputs)
    assert result["sense_count"] == 3
    assert result["reviewed_step_count"] == 2
    assert result["unresolved_count"] == 1
    rows = {row["sense_id"]: row["morphology"] for row in result["senses"]}
    assert rows["rebuild-verb"]["affix_span"] == [0, 2]
    assert rows["rebuild-verb"]["written_base_span"] == [2, 7]
    assert rows["rebuild-verb"]["base"] == "build"
    assert rows["readable-adj"]["affix_span"] == [4, 8]
    assert rows["readable-adj"]["written_base_span"] == [0, 4]
    assert rows["readable-adj"]["derived_pos"] == "Adjective"
    assert rows["repaint-verb"] == {"status": "unresolved", "reason": "NOT_REVIEWED"}
    assert result == sidecar(*inputs)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("pattern_id", "unknown"),
        ("pattern_id", "suffix-able"),
        ("base_pos", "Unknown"),
        ("derived_pos", "Adjective"),
        ("base_meaning_fa", ""),
        ("review_note", " "),
    ],
)
def test_invalid_reviewed_morphology_rejected(inputs, field, value):
    review = json.loads(inputs[4].read_bytes())
    review["entries"][0][field] = value
    _write(inputs[4], review)
    with pytest.raises(ValueError):
        sidecar(*inputs[:4], inputs[4], hashlib.sha256(inputs[4].read_bytes()).hexdigest())


def test_incomplete_duplicate_and_invalid_unresolved_review_rejected(inputs):
    review = json.loads(inputs[4].read_bytes())
    review["entries"].pop()
    _write(inputs[4], review)
    with pytest.raises(ValueError, match="cover every"):
        sidecar(*inputs[:4], inputs[4], hashlib.sha256(inputs[4].read_bytes()).hexdigest())

    review["entries"].append(review["entries"][0])
    _write(inputs[4], review)
    with pytest.raises(ValueError):
        sidecar(*inputs[:4], inputs[4], hashlib.sha256(inputs[4].read_bytes()).hexdigest())


def test_unresolved_reason_and_pattern_reconstruction_are_checked(inputs):
    review = json.loads(inputs[4].read_bytes())
    review["entries"][2]["reason"] = "NO_AFFIX_EXISTS"
    _write(inputs[4], review)
    with pytest.raises(ValueError, match="unresolved"):
        sidecar(*inputs[:4], inputs[4], hashlib.sha256(inputs[4].read_bytes()).hexdigest())

    profile = json.loads(inputs[2].read_bytes())
    profile["patterns"][0]["members"][0]["written_base"] = "buildx"
    new_profile_pin = _write(inputs[2], profile)
    review["affix_profile_sha256"] = new_profile_pin
    review["entries"][2]["reason"] = "NOT_REVIEWED"
    new_review_pin = _write(inputs[4], review)
    with pytest.raises(ValueError, match="reconstruction"):
        sidecar(
            inputs[0],
            inputs[1],
            inputs[2],
            new_profile_pin,
            inputs[4],
            new_review_pin,
        )


def test_digest_snapshot_and_catalog_coverage_rejected(inputs):
    with pytest.raises(ValueError, match="digest"):
        sidecar(inputs[0], "wrong", *inputs[2:])
    with pytest.raises(ValueError, match="digest"):
        sidecar(*inputs[:2], inputs[2], "wrong", *inputs[4:])

    catalog = json.loads(inputs[0].read_bytes())
    catalog["snapshot_sha256"] = "different"
    new_catalog_pin = _write(inputs[0], catalog)
    review = json.loads(inputs[4].read_bytes())
    review["catalog_sha256"] = new_catalog_pin
    new_review_pin = _write(inputs[4], review)
    with pytest.raises(ValueError, match="Incompatible pinned affix"):
        sidecar(
            inputs[0],
            new_catalog_pin,
            inputs[2],
            inputs[3],
            inputs[4],
            new_review_pin,
        )


def test_cli_is_deterministic_private_and_exclusive(inputs, tmp_path, capsys):
    catalog, cpin, profile, ppin, review, rpin = inputs
    argv = [
        "--catalog",
        str(catalog),
        "--catalog-sha256",
        cpin,
        "--affix-profile",
        str(profile),
        "--affix-profile-sha256",
        ppin,
        "--review",
        str(review),
        "--review-sha256",
        rpin,
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*argv, "--output", str(first)]) == 0
    assert main([*argv, "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert stat.S_IMODE(first.stat().st_mode) == 0o600
    assert main([*argv, "--output", str(first)]) == 1
    captured = capsys.readouterr()
    assert "rebuild" not in captured.out
    assert str(tmp_path) not in captured.err
