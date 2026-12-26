import copy

import pytest

from english_exam.m4_context_evaluation import VERSION, build_packet, validate_review


def _candidate(lesson, sentence_id, text):
    return {
        "candidate_lesson_ids": [lesson],
        "english": {"sentence_id": sentence_id, "text": text, "headword_span": [0, 4]},
        "headword": "word",
        "translation": None,
    }


def _inputs():
    candidates = [_candidate("l1", i, f"word sentence {i}") for i in range(1, 5)]

    def report(shortlist):
        return {
            "ledger_sha256": "ledger",
            "candidates": candidates,
            "lesson_rankings": [
                {
                    "lesson_id": "l1",
                    "headword": "word",
                    "shortlist": [{"sentence_id": i} for i in shortlist],
                }
            ],
        }

    ledger = {
        "lesson_drafts": [
            {"lesson_id": "l1", "headword": "word", "pos": "noun", "meaning_fa": "معنا"}
        ]
    }
    return report([1, 2]), report([2, 3]), ledger


def test_packet_stratifies_full_pool_including_neither_and_hides_membership():
    packet, key = build_packet(*_inputs(), per_stratum=10)
    assert packet["sampling"]["available"] == {
        "both": 1,
        "sense_only": 1,
        "structural_only": 1,
        "neither": 1,
    }
    assert set(key["rows"].values()) == {"both", "sense_only", "structural_only", "neither"}
    assert all("membership" not in row for row in packet["rows"])
    assert all(row["labels"] is None for row in packet["rows"])


def test_packet_reproducible_and_rejects_bad_links():
    packet, key = build_packet(*_inputs(), per_stratum=1)
    assert (packet, key) == build_packet(*_inputs(), per_stratum=1)
    sense, structural, ledger = _inputs()
    structural["ledger_sha256"] = "other"
    with pytest.raises(ValueError, match="different lesson ledgers"):
        build_packet(sense, structural, ledger)


def test_validation_keeps_three_dimensions_independent_and_requires_rationale():
    packet, _ = build_packet(*_inputs())
    labels = {
        row["id"]: {
            "sense_fit": "fits_target",
            "pedagogical_suitability": "suitable",
            "translation_quality": "not_available",
            "reviewer": "reviewer-1",
            "rationale": "Sentence contains the intended use.",
        }
        for row in packet["rows"]
    }
    review = {"version": VERSION, "rows": labels}
    assert validate_review(packet, review) == {
        "status": "LABELS_VALIDATED_NOT_CONTENT_APPROVED",
        "row_count": 4,
    }
    broken = copy.deepcopy(review)
    broken["rows"][packet["rows"][0]["id"]]["translation_quality"] = "accurate"
    with pytest.raises(ValueError, match="Translation is unavailable"):
        validate_review(packet, broken)
    broken["rows"][packet["rows"][0]["id"]]["translation_quality"] = "not_available"
    broken["rows"][packet["rows"][0]["id"]]["rationale"] = ""
    with pytest.raises(ValueError, match="Missing rationale"):
        validate_review(packet, broken)
    broken["rows"][packet["rows"][0]["id"]]["rationale"] = "Review evidence."
    # Translation labels can be valid independently, but must remain explicit.
    assert validate_review(packet, broken)["row_count"] == 4


def test_blind_batches_are_partial_and_bound_to_the_packet():
    import hashlib
    import json

    from english_exam.m4_context_evaluation import validate_batches

    packet, _ = build_packet(*_inputs())
    labels = {
        "sense_fit": "uncertain",
        "pedagogical_suitability": "uncertain",
        "translation_quality": "not_available",
        "reviewer": "assistant",
        "rationale": "No distinguishing clue",
        "pos_compatible": "yes",
        "natural": "yes",
        "useful_context": "no",
        "morphology_relevant": "uncertain",
        "ambiguous": "yes",
        "confidence": "low",
    }
    batch = {
        "version": VERSION,
        "scope": "assistant_provisional",
        "packet_digest": hashlib.sha256(
            json.dumps(packet, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest(),
        "rows": {packet["rows"][0]["id"]: labels},
    }
    assert validate_batches(packet, [batch])["remaining"] == 3
    with pytest.raises(ValueError):
        validate_review(packet, batch)
    with pytest.raises(ValueError):
        validate_batches(packet, [batch, batch])
    labels.pop("natural")
    with pytest.raises(ValueError, match="natural"):
        validate_batches(packet, [batch])
    packet["rows"][0]["sentence"] = "changed"
    with pytest.raises(ValueError, match="batch"):
        validate_batches(packet, [batch])


def test_comparison_requires_complete_coverage_and_weights_strata():
    import hashlib
    import json

    from english_exam.m4_context_evaluation import compare_locked

    packet, key = build_packet(*_inputs(), per_stratum=1)
    packet["sampling"]["available"]["both"] = 3
    batch = {
        "version": VERSION,
        "scope": "assistant_provisional",
        "packet_digest": hashlib.sha256(
            json.dumps(packet, sort_keys=True, ensure_ascii=False).encode()
        ).hexdigest(),
        "rows": {
            i: {
                "reviewer": "fixture",
                "rationale": "Synthetic comparison",
                "translation_quality": "not_available",
                "sense_fit": "fits_target" if g == "both" else "uncertain",
                "natural": "yes",
                "ambiguous": "no",
                "useful_context": "yes",
                "pos_compatible": "yes",
                "pedagogical_suitability": "suitable",
                "morphology_relevant": "no",
                "confidence": "high",
            }
            for i, g in key["rows"].items()
        },
    }
    result = compare_locked(packet, key, [batch])
    assert result["sense"]["sample"] == 2
    assert result["sense"]["usable"] == {"sample_hits": 1, "estimated_rate": 0.75}
    batch["rows"].popitem()
    with pytest.raises(ValueError, match="Incomplete"):
        compare_locked(packet, key, [batch])
