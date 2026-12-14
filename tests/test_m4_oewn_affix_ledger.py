"""Synthetic review contract checks; no private lexical artifacts in CI."""

from copy import deepcopy

import pytest

from english_exam.m4_oewn_affix_ledger import (
    FILES,
    check_contexts,
    check_lesson,
    main,
    sentence,
    validate,
)


@pytest.fixture
def lesson_packet():
    packet = {
        "form": "reusable",
        "base": "reuse",
        "pattern_id": "test-pattern",
        "base_pos": "verb",
        "derived_pos": "adjective",
        "derived_direct_sense_ids": ["synthetic"],
    }
    lesson = {
        "identity": ["reusable", "reuse", "test-pattern", "verb", "adjective"],
        "headword": "reusable",
        "pos": "adjective",
        "selected_sense_id": None,
        "proposed_oewn_sense_id": "synthetic",
        "status": "AUTHORED_PROVISIONAL_NOT_CATALOG",
        "meaning_fa": "قابل استفاده مجدد",
        "study_en": "A reusable component reduces costs.",
        "study_fa": "یک مؤلفه چندبارمصرف هزینه‌ها را کاهش می‌دهد.",
        "practice_en": "We prefer reusable parts whenever possible.",
        "practice_fa": "تا حد امکان قطعات چندبارمصرف را ترجیح می‌دهیم.",
    }
    return lesson, packet


def test_lesson_contract_retains_null_and_proposed_ids(lesson_packet):
    lesson, packet = lesson_packet
    check_lesson(lesson, packet)
    lesson["proposed_oewn_sense_id"] = None
    check_lesson(lesson, packet)


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("selected_sense_id", "synthetic", "Selected Sense"),
        ("proposed_oewn_sense_id", "unknown", "Unknown Sense"),
        ("pos", "noun", "POS mismatch"),
        ("status", "APPROVED", "Lesson status"),
        ("practice_en", "A reusable component reduces costs.", "Repeated sentence"),
        ("meaning_fa", " ", "Missing Persian"),
    ],
)
def test_invalid_lesson_contract_rejected(lesson_packet, field, value, message):
    lesson, packet = lesson_packet
    lesson[field] = value
    with pytest.raises(ValueError, match=message):
        check_lesson(lesson, packet)


def test_grammar_transfer_phrase_is_explicit():
    sentence("In contrast to the old plan, this one works.", "in contrast to", phrase=True)
    with pytest.raises(ValueError, match="target"):
        sentence("In contrast to the old plan, this one works.", "in contrast to")
    with pytest.raises(ValueError, match="target"):
        sentence("The reusable reusable part saves money.", "reusable")


def test_diagnostic_context_and_reference():
    ctx = {
        "document_sha256": "synthetic",
        "target_offset_in_excerpt": 4,
        "role": "stem",
        "year": 1405,
    }
    packet = {
        "base_contexts": [],
        "form_contexts": [ctx],
        "derived_direct_sense_ids": ["synthetic"],
    }
    record = {
        "base_context_count": 0,
        "form_context_reviews": [
            {
                "context_index": 0,
                "document_sha256": "synthetic",
                "target_offset_in_excerpt": 4,
                "source_ref": {"role": "stem", "year": 1405},
                "proposed_sense_id": "synthetic",
            }
        ],
    }
    check_contexts(packet, record, "diagnostic")
    bad = deepcopy(record)
    bad["form_context_reviews"][0]["target_offset_in_excerpt"] = 5
    with pytest.raises(ValueError, match="Context provenance"):
        check_contexts(packet, bad, "diagnostic")


def test_remaining_edge_indices_not_silently_removed():
    packet = {
        "base_observed": False,
        "sense_edge_evidence": [{"edge_index": 12}],
        "form_contexts": [],
        "base_contexts": [],
    }
    record = {
        "base_observed": False,
        "source_edge_indices": [12],
        "form_context_refs": [],
        "base_context_refs": [],
    }
    check_contexts(packet, record, "remaining")
    record["source_edge_indices"] = []
    with pytest.raises(ValueError, match="Edge indices"):
        check_contexts(packet, record, "remaining")


def test_wrong_digest_fails_closed(tmp_path, capsys):
    (tmp_path / FILES["ledger"][0]).write_text("{}")
    assert main(["--directory", str(tmp_path)]) == 1
    assert "Input digest mismatch" in capsys.readouterr().err


def test_full_ledger_coverage_rejects_missing_review():
    common = {"rights_status": "UNVERIFIED", "parent_sha256": "p", "source_sha256s": {}}
    provisional = {**common, "status": "ASSISTANT_PROVISIONAL_NOT_CATALOG"}
    candidate = {
        "form": "reusable",
        "base": "reuse",
        "pattern_id": "test-pattern",
        "base_pos": "verb",
        "derived_pos": "adjective",
        "affix": "able",
        "affix_span": [4, 8],
        "written_base": "reus",
        "position": "suffix",
        "surface_count": 1,
        "evidence_kind": "OEWN_SENSE_EDGE",
        "selected_sense_id": None,
        "base_observed": False,
        "sense_edge_evidence": [{"edge_index": 12}],
        "form_contexts": [],
        "base_contexts": [],
    }
    record = {
        **candidate,
        "source_edge_indices": [12],
        "form_context_refs": [],
        "base_context_refs": [],
    }
    ledger = {
        **provisional,
        "version": "oewn-affix-review-ledger-r1",
        "source_artifact_sha256s": {
            name: pin for key, (name, pin) in FILES.items() if key != "ledger"
        },
        "reviews": [
            {
                "identity": ["reusable", "reuse", "test-pattern", "verb", "adjective"],
                "review_source": "remaining",
                "review_index": 1,
                "review": record,
                "review_artifact": FILES["remaining"][0],
                "selected_sense_id": None,
                "status": "PROVISIONAL_REVIEW_NOT_ACCEPTED",
            }
        ],
        "lesson_drafts": [],
        "remaining_transfer_exercises": [],
        "competing_forms": {},
        "counts": {
            "proposals": 1,
            "distinct_forms": 1,
            "competing_forms": 0,
            "lesson_drafts": 0,
            "lesson_drafts_with_proposed_oewn_id": 0,
            "transfer_exercises": 0,
        },
    }
    packets = {**common, "status": "UNREVIEWED_PRIVATE_CANDIDATES"}
    bundle = {
        "ledger": ledger,
        "diagnostic_packets": {**packets, "review_packets": []},
        "remaining_packets": {**packets, "batches": [{"review_packets": [candidate]}]},
        "diagnostic": {
            **provisional,
            "packet_sha256": FILES["diagnostic_packets"][1],
            "reviews": [],
            "lessons": [],
        },
        "remaining": {
            **provisional,
            "packet_sha256": FILES["remaining_packets"][1],
            "reviews": [record],
            "lesson_drafts": [],
            "transfer_exercises": [],
        },
    }
    assert validate(bundle)["accepted_senses"] == 0
    ledger["reviews"] = []
    with pytest.raises(ValueError, match="Missing ledger reviews"):
        validate(bundle)
