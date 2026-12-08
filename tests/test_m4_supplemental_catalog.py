import hashlib
import json

import pytest

from english_exam.m4_supplemental_catalog import catalog, main
from english_exam.m4_unit_lexical_profile import _json_bytes


def _write(path, value):
    path.write_bytes(_json_bytes(value))
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def inputs(tmp_path):
    source = {
        "version": "supplemental-headwords-v1",
        "source_id": "synthetic-a",
        "revision": "1",
        "rights_status": "LOCAL_ANALYSIS_REVIEWED",
        "headwords": ["plant", "refill"],
    }
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    sources = [
        (a, _write(a, source)),
        (
            b,
            _write(
                b,
                {**source, "source_id": "synthetic-b", "headwords": ["Plant", "repaint"]},
            ),
        ),
    ]
    bank = {
        "version": "context-lesson-bank-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "snapshot_sha256": "snapshot",
        "lesson_count": 1,
        "lessons": [
            {
                "artifact_sha256": "artifact",
                "unit_id": "unit",
                "cluster_id": "cluster",
                "prompt_sha256": "prompt",
                "target": "plant",
                "pos": "Noun",
            }
        ],
    }
    bp, rp = tmp_path / "bank.json", tmp_path / "review.json"
    bank_pin = _write(bp, bank)
    first = {
        "sense_id": "plant-living",
        "headword": "plant",
        "pos": "Noun",
        "meaning_fa": "گیاه",
        "study": "The plant needs more sunlight.",
        "study_fa": "گیاه به نور بیشتری نیاز دارد.",
        "practice": "She placed the plant near a window.",
        "practice_fa": "او گیاه را کنار پنجره گذاشت.",
        "origin": "AUTHORED_PROVISIONAL",
        "bank_link": {
            "artifact_sha256": "artifact",
            "unit_id": "unit",
            "review_note": "Proposed match; independent review pending.",
        },
    }
    second = {
        **first,
        "sense_id": "plant-factory",
        "meaning_fa": "کارخانه",
        "study": "The plant produces electric motors.",
        "study_fa": "کارخانه موتور الکتریکی تولید می‌کند.",
        "practice": "They built a plant near the port.",
        "practice_fa": "آنها کارخانه‌ای نزدیک بندر ساختند.",
        "bank_link": None,
    }
    review = {
        "version": "supplemental-sense-review-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "source_sha256s": [pin for _, pin in sources],
        "bank_sha256": bank_pin,
        "senses": [first, second],
    }
    return sources, bp, bank_pin, rp, _write(rp, review)


def test_multiple_sources_and_distinct_senses(inputs):
    result = catalog(*inputs)
    assert result["sense_count"] == 2
    assert result["distinct_headwords"] == 1
    assert result["proposed_bank_links"] == 1
    assert result["scope"] == "PRIVATE_AUTHORING_ONLY"
    factory, living = result["senses"]
    assert factory["bank_link"] is None
    assert living["bank_link"]["status"] == "PROPOSED_ONLY"
    assert living["bank_link"]["cluster_id"] == "cluster"
    assert living["study_span"] == [4, 9]
    assert living["headword_source_sha256s"] == sorted(pin for _, pin in inputs[0])
    assert factory["headword_source_sha256s"] == living["headword_source_sha256s"]
    assert result == catalog(*inputs)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("sense_id", "plant-living"),
        ("headword", "unknown"),
        ("headword", "Plant"),
        ("pos", "Unknown"),
        ("meaning_fa", " گیاه "),
        ("study", "The plant needs more sunlight."),
        ("practice", "The plant and plant are different."),
        ("study_fa", ""),
        ("origin", "TEXTBOOK"),
        ("bank_link", {"artifact_sha256": "bad", "unit_id": "unit", "review_note": "x"}),
        ("bank_link", {"artifact_sha256": "artifact", "unit_id": "unit", "review_note": "x"}),
    ],
)
def test_invalid_sense_rejected(inputs, field, value):
    review = json.loads(inputs[-2].read_bytes())
    review["senses"][1][field] = value
    with pytest.raises(ValueError):
        catalog(*inputs[:-1], _write(inputs[-2], review))


def test_unverified_source_and_pin_rejected(inputs):
    sources = inputs[0]
    with pytest.raises(ValueError, match="digest"):
        catalog(*inputs[:-1], "wrong")
    with pytest.raises(ValueError, match="digest"):
        catalog(inputs[0], inputs[1], "wrong", *inputs[3:])
    path, _ = sources[0]
    value = json.loads(path.read_bytes())
    value["rights_status"] = "UNVERIFIED"
    sources[0] = (path, _write(path, value))
    with pytest.raises(ValueError, match="locally reviewed"):
        catalog(*inputs)


def test_bank_pos_mismatch_and_source_binding(inputs):
    review = json.loads(inputs[-2].read_bytes())
    review["senses"][0]["pos"] = "Verb"
    with pytest.raises(ValueError, match="bank link"):
        catalog(*inputs[:-1], _write(inputs[-2], review))
    review["source_sha256s"] = []
    with pytest.raises(ValueError, match="review"):
        catalog(*inputs[:-1], _write(inputs[-2], review))


def test_cli_exclusive_and_private(inputs, tmp_path, capsys):
    sources, bank, bank_pin, review, review_pin = inputs
    argv = []
    for path, pin in sources:
        argv.extend(["--source", str(path), pin])
    argv.extend(
        [
            "--bank",
            str(bank),
            "--bank-sha256",
            bank_pin,
            "--review",
            str(review),
            "--review-sha256",
            review_pin,
        ]
    )
    a, b = tmp_path / "catalog-a.json", tmp_path / "catalog-b.json"
    assert main([*argv, "--output", str(a)]) == 0
    assert main([*argv, "--output", str(b)]) == 0
    assert a.read_bytes() == b.read_bytes()
    assert main([*argv, "--output", str(a)]) == 1
    captured = capsys.readouterr()
    assert "plant" not in captured.out
    assert str(tmp_path) not in captured.err
