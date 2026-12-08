import hashlib
import stat

import pytest

from english_exam.m4_tatoeba_review import main, review
from english_exam.m4_unit_lexical_profile import _json_bytes


def _license(license_id, author):
    if license_id == "CC0 1.0":
        return {
            "id": license_id,
            "url": "https://creativecommons.org/publicdomain/zero/1.0/",
            "attribution_required": False,
            "author": author,
        }
    return {
        "id": license_id,
        "url": "https://creativecommons.org/licenses/by/2.0/fr/",
        "attribution_required": True,
        "author": author,
    }


def _candidate(word, sense_ids, english_id, translation_id, text, license_id="CC BY 2.0 FR"):
    english_author = None if license_id == "CC0 1.0" else f"author-{english_id}"
    translation_author = f"author-{translation_id}"
    start = text.lower().index(word)
    return {
        "headword": word,
        "candidate_sense_ids": sorted(sense_ids),
        "english": {
            "sentence_id": english_id,
            "text": text,
            "headword_span": [start, start + len(word)],
            "author": english_author,
            "date_modified": "2026-12-01",
            "url": f"https://tatoeba.org/en/sentences/show/{english_id}",
            "license": _license(license_id, english_author),
        },
        "translation": {
            "sentence_id": translation_id,
            "text": "یک ترجمهٔ آزمایشی برای بازبینی.",
            "author": translation_author,
            "date_modified": "2026-12-02",
            "url": f"https://tatoeba.org/en/sentences/show/{translation_id}",
            "license": _license("CC BY 2.0 FR", translation_author),
        },
        "pair_relation": "PERSIAN_SENTENCE_DIRECTLY_TRANSLATED_FROM_ENGLISH",
        "status": "NEEDS_BILINGUAL_AND_SENSE_REVIEW",
    }


def _decision(candidate, sense_id, decision, semantic, translation, rights, suitability):
    return {
        "headword": candidate["headword"],
        "english_sentence_id": candidate["english"]["sentence_id"],
        "translation_sentence_id": candidate["translation"]["sentence_id"],
        "sense_id": sense_id,
        "decision": decision,
        "semantic_review": semantic,
        "translation_review": translation,
        "rights_review": rights,
        "suitability_review": suitability,
        "review_note": "Synthetic reviewer note for this test case.",
    }


@pytest.fixture
def inputs(tmp_path):
    candidates = [
        _candidate("rebuild", ["rebuild-verb"], 1, 2, "They rebuild the old bridge today."),
        _candidate(
            "readable",
            ["readable-adj"],
            3,
            4,
            "The readable label is on the package.",
            "CC0 1.0",
        ),
        _candidate(
            "plant",
            ["plant-factory", "plant-living"],
            5,
            6,
            "The plant needs more water today.",
        ),
    ]
    packet = {
        "version": "tatoeba-sentence-candidates-v1",
        "status": "CANDIDATE_NEEDS_SEMANTIC_REVIEW",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "catalog_sha256": "c" * 64,
        "source": {
            "source_id": "tatoeba",
            "release": "synthetic-2026-12-08",
            "downloads_url": "https://tatoeba.org/en/downloads",
            "terms_url": "https://tatoeba.org/en/terms_of_use",
            "archive_sha256": {
                "sentences_detailed": "a" * 64,
                "links": "b" * 64,
                "sentences_base": "d" * 64,
                "sentences_cc0": "e" * 64,
            },
        },
        "language_codes": {"english": "eng", "translation": "pes"},
        "headword_count": 3,
        "headwords_with_candidates": 3,
        "headwords_without_candidates": 0,
        "pairs_examined": 3,
        "eligible_pairs": 3,
        "license_incompatible_pairs": 0,
        "pairs_missing_required_author_attribution": 0,
        "ambiguous_or_invalid_headword_occurrences": 0,
        "candidate_count": 3,
        "max_per_headword": 5,
        "candidates": candidates,
    }
    decisions = [
        _decision(
            candidates[0],
            "rebuild-verb",
            "ACCEPT",
            "MATCHES_SENSE",
            "ACCURATE",
            "COMPATIBLE",
            "SUITABLE",
        ),
        _decision(
            candidates[1],
            "readable-adj",
            "REJECT",
            "MATCHES_SENSE",
            "INACCURATE",
            "COMPATIBLE",
            "SUITABLE",
        ),
        _decision(
            candidates[2],
            "plant-living",
            "HOLD",
            "UNREVIEWED",
            "ACCURATE",
            "COMPATIBLE",
            "UNREVIEWED",
        ),
    ]
    review_doc = {
        "version": "tatoeba-sentence-review-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "candidates_sha256": None,
        "decisions": decisions,
    }
    cp, rp = tmp_path / "candidates.json", tmp_path / "review.json"
    cp.write_bytes(_json_bytes(packet))
    cpin = hashlib.sha256(cp.read_bytes()).hexdigest()
    review_doc["candidates_sha256"] = cpin
    rp.write_bytes(_json_bytes(review_doc))
    rpin = hashlib.sha256(rp.read_bytes()).hexdigest()
    return cp, cpin, rp, rpin


def test_accepted_rejected_and_hold_are_separate(inputs):
    result = review(*inputs)
    assert result["counts"] == {
        "candidate_count": 3,
        "reviewed_count": 3,
        "accepted_count": 1,
        "rejected_count": 1,
        "hold_count": 1,
        "unreviewed_count": 0,
    }
    assert len(result["accepted"]) == 1
    accepted = result["accepted"][0]
    assert accepted["sense_id"] == "rebuild-verb"
    assert accepted["status"] == "REVIEWED_ACCEPTED_PRIVATE_CANDIDATE"
    assert accepted["english"]["license"]["author"] == "author-1"
    assert result["decisions"][0]["decision"] == "HOLD"
    assert result == review(*inputs)


def test_partial_review_preserves_unreviewed_candidates(inputs):
    import json

    cp, cpin, rp, _ = inputs
    document = json.loads(rp.read_bytes())
    document["decisions"] = document["decisions"][:1]
    rp.write_bytes(_json_bytes(document))
    result = review(cp, cpin, rp, hashlib.sha256(rp.read_bytes()).hexdigest())
    assert result["counts"]["reviewed_count"] == 1
    assert result["counts"]["unreviewed_count"] == 2
    assert result["counts"]["accepted_count"] == 1


@pytest.mark.parametrize(
    ("decision", "semantic", "translation", "rights", "suitability"),
    [
        ("ACCEPT", "MATCHES_SENSE", "ACCURATE", "UNREVIEWED", "SUITABLE"),
        ("REJECT", "MATCHES_SENSE", "ACCURATE", "COMPATIBLE", "SUITABLE"),
        ("HOLD", "MISMATCH", "UNREVIEWED", "UNREVIEWED", "UNREVIEWED"),
        ("HOLD", "MATCHES_SENSE", "ACCURATE", "COMPATIBLE", "SUITABLE"),
    ],
)
def test_decision_requires_consistent_review_states(
    inputs, decision, semantic, translation, rights, suitability
):
    import json

    cp, cpin, rp, _ = inputs
    document = json.loads(rp.read_bytes())
    entry = document["decisions"][0]
    entry.update(
        decision=decision,
        semantic_review=semantic,
        translation_review=translation,
        rights_review=rights,
        suitability_review=suitability,
    )
    rp.write_bytes(_json_bytes(document))
    with pytest.raises(ValueError):
        review(cp, cpin, rp, hashlib.sha256(rp.read_bytes()).hexdigest())


def test_unknown_sense_duplicate_decision_and_candidate_tampering_rejected(inputs):
    import json

    cp, cpin, rp, _ = inputs
    document = json.loads(rp.read_bytes())
    document["decisions"][0]["sense_id"] = "not-a-candidate-sense"
    rp.write_bytes(_json_bytes(document))
    with pytest.raises(ValueError, match="decision"):
        review(cp, cpin, rp, hashlib.sha256(rp.read_bytes()).hexdigest())

    document["decisions"][0]["sense_id"] = "rebuild-verb"
    document["decisions"].append(document["decisions"][0])
    rp.write_bytes(_json_bytes(document))
    with pytest.raises(ValueError, match="duplicate"):
        review(cp, cpin, rp, hashlib.sha256(rp.read_bytes()).hexdigest())

    packet = json.loads(cp.read_bytes())
    packet["candidates"][0]["english"]["headword_span"] = [0, 1]
    cp.write_bytes(_json_bytes(packet))
    with pytest.raises(ValueError, match="span"):
        review(
            cp,
            hashlib.sha256(cp.read_bytes()).hexdigest(),
            rp,
            hashlib.sha256(rp.read_bytes()).hexdigest(),
        )


def test_digest_and_license_lineage_are_enforced(inputs):
    import json

    cp, _, rp, rpin = inputs
    with pytest.raises(ValueError, match="digest"):
        review(cp, "0" * 64, rp, rpin)

    packet = json.loads(cp.read_bytes())
    packet["candidates"][0]["translation"]["license"] = _license("CC0 1.0", None)
    packet["candidates"][0]["translation"]["author"] = None
    cp.write_bytes(_json_bytes(packet))
    new_cpin = hashlib.sha256(cp.read_bytes()).hexdigest()
    document = json.loads(rp.read_bytes())
    document["candidates_sha256"] = new_cpin
    rp.write_bytes(_json_bytes(document))
    with pytest.raises(ValueError, match="Incompatible CC BY"):
        review(cp, new_cpin, rp, hashlib.sha256(rp.read_bytes()).hexdigest())


def test_cli_is_deterministic_private_and_exclusive(inputs, tmp_path, capsys):
    cp, cpin, rp, rpin = inputs
    argv = [
        "--candidates",
        str(cp),
        "--candidates-sha256",
        cpin,
        "--review",
        str(rp),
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
