import hashlib
import json
from copy import deepcopy

import pytest

from english_exam.m4_context_expansion import audit, main


def _write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _lesson(unit, target):
    return {
        "artifact_sha256": "a",
        "unit_id": unit,
        "cluster_id": unit,
        "prompt_sha256": unit,
        "target": target,
        "meaning_fa": "معنی",
        "source_question_id": "q",
        "source_ref": "q:1",
        "source_span": {"kind": "option", "start": 0, "end": len(target)},
        "origin": "AUTHORED_PROVISIONAL",
        "study": f"We must {target} the tank.",
        "practice": f"We should {target} the bottle.",
        "study_span": [8, 8 + len(target)],
        "practice_span": [10, 10 + len(target)],
        "morphology": None,
    }


@pytest.fixture
def artifacts():
    old, candidate, other = (
        _lesson("u", "refill"),
        _lesson("v", "repaint"),
        _lesson("w", "rebuild"),
    )
    previous = {
        "version": "context-lesson-bank-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "snapshot_sha256": "snapshot",
        "unit_profile_sha256": "profile",
        "affix_profile_sha256": "affix",
        "review_sha256": "review1",
        "eligible_units": 4,
        "lesson_count": 1,
        "distinct_targets": 1,
        "morphology_count": 0,
        "lessons": [old],
    }
    packet = {
        "version": "context-authoring-packet-v1",
        "status": "AUTHORING_ONLY",
        "snapshot_sha256": "snapshot",
        "unit_profile_sha256": "profile",
        "eligible_units": 4,
        "limit": 2,
        "dispositions": {"existing_lesson": 1, "selected_for_authoring": 2, "outside_scope": 1},
        "candidates": [
            {**row, "status": "NEEDS_AUTHORING_AND_REVIEW"} for row in (candidate, other)
        ],
    }
    expanded = deepcopy(previous)
    expanded.update(
        review_sha256="review2",
        lesson_count=2,
        distinct_targets=2,
        lessons=[deepcopy(old), deepcopy(candidate)],
    )
    return previous, packet, expanded


def _args(tmp_path, artifacts):
    previous, packet, expanded = artifacts
    old, batch, new = (tmp_path / name for name in ("old.json", "packet.json", "new.json"))
    old_pin = _write(old, previous)
    packet["bank_sha256"] = old_pin
    return old, old_pin, batch, _write(batch, packet), new, _write(new, expanded)


def test_partial_batch_append_preserves_old(tmp_path, artifacts):
    args = _args(tmp_path, artifacts)
    result = audit(*args)
    assert result["added_lessons"] == 1
    assert result["packet_candidates_not_added"] == 1
    assert result["eligible_without_lesson"] == 2
    assert result["status"] == "APPEND_ONLY_PROVISIONAL"
    assert "lessons" not in result
    assert "candidates" not in result
    assert result == audit(*args)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("meaning_fa", "changed"),
        ("study", "We must refill the cup."),
        ("source_ref", "q:2"),
    ],
)
def test_old_lesson_edits_rejected(tmp_path, artifacts, field, value):
    artifacts[2]["lessons"][0][field] = value
    with pytest.raises(ValueError, match="Previous lesson"):
        audit(*_args(tmp_path, artifacts))


@pytest.mark.parametrize("field", ["cluster_id", "prompt_sha256", "source_ref", "meaning_fa"])
def test_new_lesson_must_match_packet(tmp_path, artifacts, field):
    artifacts[2]["lessons"][1][field] = "changed"
    with pytest.raises(ValueError, match="packet metadata"):
        audit(*_args(tmp_path, artifacts))


def test_unselected_identity_rejected(tmp_path, artifacts):
    artifacts[2]["lessons"][1]["unit_id"] = "unknown"
    with pytest.raises(ValueError, match="only packet candidates"):
        audit(*_args(tmp_path, artifacts))


def test_deleted_prior_lesson_rejected(tmp_path, artifacts):
    expanded = artifacts[2]
    expanded["lessons"].pop(0)
    expanded.update(lesson_count=1, distinct_targets=1)
    with pytest.raises(ValueError, match="Previous lesson"):
        audit(*_args(tmp_path, artifacts))


def test_revision_and_pin_mismatch_rejected(tmp_path, artifacts):
    args = _args(tmp_path, artifacts)
    with pytest.raises(ValueError, match="digest"):
        audit(*args[:-1], "wrong")
    artifacts[2]["affix_profile_sha256"] = "other"
    with pytest.raises(ValueError, match="revisions"):
        audit(*_args(tmp_path, artifacts))


def test_packet_count_mismatch_rejected(tmp_path, artifacts):
    artifacts[1]["dispositions"]["outside_scope"] = 2
    with pytest.raises(ValueError, match="coverage"):
        audit(*_args(tmp_path, artifacts))


def test_cli_exclusive_and_deterministic(tmp_path, artifacts):
    args = _args(tmp_path, artifacts)
    argv = []
    for name, path, pin in zip(
        ("previous-bank", "packet", "expanded-bank"), args[::2], args[1::2], strict=True
    ):
        argv.extend([f"--{name}", str(path), f"--{name}-sha256", pin])
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*argv, "--output", str(first)]) == 0
    assert main([*argv, "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert main([*argv, "--output", str(first)]) == 1
    for path, pin in zip(args[::2], args[1::2], strict=True):
        assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
