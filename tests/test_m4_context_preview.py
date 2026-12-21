import hashlib
import json
from dataclasses import replace

import pytest

from english_exam.m4_context_catalog import PENDING, bind_context_catalog, validate_pairs
from english_exam.m4_context_preview import main, render
from english_exam.m4_events import UnitMetadata

PIN = "a" * 64


@pytest.fixture
def inputs():
    rows = []
    notes = []
    for unit in ("one", "two"):
        row = {
            "artifact_sha256": "a",
            "unit_id": unit,
            "target": "refill",
            "pos": "Verb",
            "origin": "AUTHORED_PROVISIONAL",
            "study": "Please refill the empty container.",
            "study_span": [7, 13],
            "study_fa": "original translation",
            "practice": "We must refill the tank tomorrow.",
            "practice_span": [8, 14],
            "practice_fa": "practice translation",
            "meaning_fa": "synthetic meaning",
            "source_question_id": "q",
            "source_span": {"kind": "option"},
            "morphology_status": "unresolved",
            "morphology": None,
        }
        rows.append(row)
        notes.append(
            {
                "artifact_sha256": "a",
                "unit_id": unit,
                "target": "refill",
                "status": PENDING,
                "source_question_id": "q",
                "source_kind": "option",
                "note_fa": "<review note>",
                "proposed_text_changes": {"practice_fa": "proposed translation"},
            }
        )
    return (
        {
            "version": "context-lesson-bank-v1",
            "status": "ASSISTANT_PROVISIONAL",
            "snapshot_sha256": "b",
            "lesson_count": 2,
            "eligible_units": 3,
            "distinct_targets": 1,
            "morphology_count": 0,
            "lessons": rows,
        },
        {
            "version": "context-lesson-followup-review-v1",
            "status": PENDING,
            "bank_sha256": PIN,
            "snapshot_sha256": "b",
            "not_independent_validation": True,
            "no_runtime_or_grading_change": True,
            "lesson_count": 2,
            "source_anchor_checks_passed": 2,
            "unique_sentence_pairs": 1,
            "reviews": notes,
        },
    )


def test_review_does_not_replace_original(inputs):
    before = json.dumps(inputs, sort_keys=True)
    page = render(*inputs, PIN)
    assert page.count('data-stage="study" hidden') == 2
    assert page.count('data-stage="practice" hidden') == 2
    assert page.count('class="feedback" hidden') == 4
    assert page.count("Repeated sentence pair in another unit") == 4
    assert "practice translation" in page and "proposed translation" in page
    assert "&lt;review note&gt;" in page and "<review note>" not in page
    assert "Morphology unresolved" in page
    assert "script-src 'sha256-" in page
    assert "connect-src 'none'" in page
    assert page == render(*inputs, PIN)
    assert json.dumps(inputs, sort_keys=True) == before


@pytest.mark.parametrize(
    "case", ["missing", "duplicate", "pin", "span", "field", "status", "count", "source"]
)
def test_incompatible_review_rejected(inputs, case):
    bank, review = inputs
    if case == "missing":
        review["reviews"].pop()
    elif case == "duplicate":
        review["reviews"].append(review["reviews"][0])
    elif case == "pin":
        review["bank_sha256"] = "wrong"
    elif case == "span":
        bank["lessons"][0]["study_span"] = [0, 6]
    elif case == "field":
        review["reviews"][0]["proposed_text_changes"]["meaning_fa"] = "changed"
    elif case == "status":
        review["status"] = "APPROVED"
    elif case == "count":
        review["unique_sentence_pairs"] = 2
    else:
        review["reviews"][0]["source_kind"] = "stem"
    with pytest.raises(ValueError):
        list(validate_pairs(bank, review, PIN))


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_cli_pins_and_exclusive_output(tmp_path, inputs):
    bank, review = inputs
    bp, rp = tmp_path / "bank.json", tmp_path / "review.json"
    pin = _write(bp, bank)
    review["bank_sha256"] = pin
    review_pin = _write(rp, review)
    args = [
        "--bank",
        str(bp),
        "--bank-sha256",
        pin,
        "--review",
        str(rp),
        "--review-sha256",
        review_pin,
        "--output",
    ]
    first, second = tmp_path / "first.html", tmp_path / "second.html"
    assert main([*args, str(first)]) == 0
    assert main([*args, str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*args, str(first)]) == 1
    assert main([*args, str(bp)]) == 1
    assert hashlib.sha256(bp.read_bytes()).hexdigest() == pin
    args[args.index("--review-sha256") + 1] = "wrong"
    missing = tmp_path / "missing.html"
    assert main([*args, str(missing)]) == 1
    assert not missing.exists()


@pytest.mark.parametrize(
    "position,affix,base", [("prefix", "re", "fill"), ("suffix", "able", "read")]
)
def test_word_part_recall_is_separate_and_reveal_gated(inputs, position, affix, base):
    bank, review = inputs
    row = bank["lessons"][0]
    row["morphology_status"] = "reviewed_step"
    row["morphology"] = {
        "form": row["target"],
        "position": position,
        "affix": affix,
        "base": base,
        "meaning_fa": "<affix meaning>",
        "meaning_en": "synthetic affix explanation",
        "review_note": "pending word-part review",
    }
    # The suffix case uses a matching authored synthetic target and spans.
    if position == "suffix":
        row.update(
            target="readable",
            study="This document is readable without special software.",
            study_span=[17, 25],
            practice="The text remains readable on small screens.",
            practice_span=[17, 25],
        )
        row["morphology"]["form"] = row["target"]
        review["reviews"][0]["target"] = row["target"]
        bank["distinct_targets"] = 2
        review["unique_sentence_pairs"] = 2
    bank["morphology_count"] = 1
    page = render(bank, review, PIN)
    assert page.count('data-stage="word-parts" hidden') == 1
    assert page.count('data-go="word-parts" data-requires-reveal hidden') == 1
    assert page.count("data-next data-requires-reveal hidden") == 2
    stage = page.split('data-stage="word-parts" hidden>', 1)[1].split("</section>", 1)[0]
    prompt, feedback = stage.split('class="feedback" hidden>', 1)
    assert "What is the base" in prompt
    assert 'id="parts-0"' in prompt
    assert "synthetic affix explanation" not in prompt
    assert "&lt;affix meaning&gt;" not in prompt
    assert "synthetic affix explanation" in feedback
    assert "&lt;affix meaning&gt;" in feedback
    assert "No automatic grading or mastery claim." in feedback
    assert "not independent transfer" in prompt


def test_unresolved_morphology_has_no_word_part_stage(inputs):
    page = render(*inputs, PIN)
    assert 'data-stage="word-parts"' not in page
    assert 'data-go="word-parts"' not in page
    assert page.count("data-next data-requires-reveal hidden") == 2


def test_invalid_affix_position_rejected(inputs):
    bank, review = inputs
    bank["morphology_count"] = 1
    row = bank["lessons"][0]
    row["morphology_status"] = "reviewed_step"
    row["morphology"] = {"form": row["target"], "position": "unknown"}
    with pytest.raises(ValueError, match="Invalid affix position"):
        list(validate_pairs(bank, review, PIN))


@pytest.fixture
def transfer_inputs(inputs):
    bank, review = inputs
    row = bank["lessons"][0]
    row["morphology_status"] = "reviewed_step"
    row["morphology"] = {
        "id": "re-repeat",
        "form": "refill",
        "position": "prefix",
        "affix": "re",
        "base": "fill",
        "meaning_fa": "again",
        "meaning_en": "repetition",
        "review_note": "provisional",
    }
    bank["morphology_count"] = 1
    sidecar = {
        "version": "context-transfer-probes-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "bank_sha256": PIN,
        "snapshot_sha256": "b",
        "probe_count": 1,
        "probes": [
            {
                "artifact_sha256": "a",
                "unit_id": "one",
                "origin": "AUTHORED_PROVISIONAL",
                "studied_target": "refill",
                "pattern_id": "re-repeat",
                "position": "prefix",
                "affix": "re",
                "target": "repack",
                "base": "pack",
                "sentence": "We must repack the damaged boxes.",
                "sentence_span": [8, 14],
                "meaning_fa": "<new meaning>",
                "translation_fa": "new translation",
                "explanation_fa": "new explanation",
            }
        ],
    }
    return bank, review, sidecar


def test_transfer_is_optional_and_reveal_gated(transfer_inputs):
    bank, review, sidecar = transfer_inputs
    before = json.dumps(transfer_inputs, sort_keys=True)
    old_page = render(bank, review, PIN)
    assert 'data-stage="transfer"' not in old_page
    page = render(bank, review, PIN, transfer=sidecar)
    assert page.count('data-stage="transfer" hidden') == 1
    assert page.count('data-go="transfer" data-requires-reveal hidden') == 1
    stage = page.split('data-stage="transfer" hidden>', 1)[1].split("</section>", 1)[0]
    prompt, feedback = stage.split('class="feedback" hidden>', 1)
    assert "<mark>repack</mark>" in prompt
    assert "new explanation" not in prompt
    assert "&lt;new meaning&gt;" in feedback
    assert "No grading or mastery transfer." in feedback
    assert json.dumps(transfer_inputs, sort_keys=True) == before


@pytest.mark.parametrize(
    "case",
    ["pin", "snapshot", "unit", "pattern", "span", "exposed", "base", "count", "feedback"],
)
def test_invalid_transfer_rejected(transfer_inputs, case):
    bank, review, sidecar = transfer_inputs
    probe = sidecar["probes"][0]
    if case == "pin":
        sidecar["bank_sha256"] = "wrong"
    elif case == "snapshot":
        sidecar["snapshot_sha256"] = "wrong"
    elif case == "unit":
        probe["unit_id"] = "two"
    elif case == "pattern":
        probe["pattern_id"] = "different"
    elif case == "span":
        probe["sentence_span"] = [0, 6]
    elif case == "exposed":
        probe.update(target="refill", base="fill")
    elif case == "base":
        probe["base"] = "wrong"
    elif case == "count":
        sidecar["probe_count"] = 2
    else:
        probe["meaning_fa"] = ""
    with pytest.raises(ValueError):
        render(bank, review, PIN, transfer=sidecar)


def test_transfer_cli_requires_both_pins(tmp_path, transfer_inputs):
    bank, review, sidecar = transfer_inputs
    bp, rp, tp = (tmp_path / name for name in ("bank.json", "review.json", "transfer.json"))
    bank_pin = _write(bp, bank)
    review["bank_sha256"] = bank_pin
    sidecar["bank_sha256"] = bank_pin
    review_pin = _write(rp, review)
    transfer_pin = _write(tp, sidecar)
    output = tmp_path / "output.html"
    args = [
        "--bank",
        str(bp),
        "--bank-sha256",
        bank_pin,
        "--review",
        str(rp),
        "--review-sha256",
        review_pin,
        "--transfer",
        str(tp),
        "--output",
        str(output),
    ]
    assert main(args) == 1
    assert not output.exists()
    assert main([*args, "--transfer-sha256", "wrong"]) == 1
    assert not output.exists()
    assert main([*args, "--transfer-sha256", transfer_pin]) == 0
    assert 'data-stage="transfer" hidden' in output.read_text(encoding="utf-8")


def test_suffix_transfer(transfer_inputs):
    bank, review, sidecar = transfer_inputs
    row = bank["lessons"][0]
    row.update(
        target="readable",
        study="This document is readable without special software.",
        study_span=[17, 25],
        practice="The text remains readable on small screens.",
        practice_span=[17, 25],
    )
    row["morphology"].update(
        id="able-possibility", form="readable", position="suffix", affix="able", base="read"
    )
    review["reviews"][0]["target"] = "readable"
    bank["distinct_targets"] = 2
    review["unique_sentence_pairs"] = 2
    sidecar["probes"][0].update(
        studied_target="readable",
        pattern_id="able-possibility",
        position="suffix",
        affix="able",
        target="washable",
        base="wash",
        sentence="The cover is washable at home.",
        sentence_span=[13, 21],
    )
    assert "<mark>washable</mark>" in render(bank, review, PIN, transfer=sidecar)


def test_transfer_target_already_in_study_sentence_rejected(transfer_inputs):
    bank, review, sidecar = transfer_inputs
    row = bank["lessons"][0]
    row["study"] = "Please refill the container and repack the box."
    review["unique_sentence_pairs"] = 2
    with pytest.raises(ValueError, match="distinct unexposed target"):
        render(bank, review, PIN, transfer=sidecar)


def test_bind_requires_exact_snapshot_and_eligible_unit(inputs):
    units = tuple(
        UnitMetadata("a", key, key, "vocabulary", 1, "MEANING_RECALL", PIN)
        for key in ("one", "two", "three")
    )
    entries = bind_context_catalog(*inputs, PIN, snapshot="b", units=units)
    assert [entry.unit for entry in entries] == list(units[:2])
    assert all(entry.review["status"] == PENDING and entry.repeated for entry in entries)
    assert all(entry.transfer is None for entry in entries)
    with pytest.raises(ValueError, match="snapshot differ"):
        bind_context_catalog(*inputs, PIN, snapshot="other", units=units)
    with pytest.raises(ValueError, match="lacks an eligible practice unit"):
        bind_context_catalog(
            *inputs,
            PIN,
            snapshot="b",
            units=(units[0], units[2], replace(units[2], unit_id="four")),
        )
