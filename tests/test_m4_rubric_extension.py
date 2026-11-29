from dataclasses import replace

import pytest

from english_exam.m4_assessment import AnswerRubric
from english_exam.m4_rubrics import ReviewedRubric, RubricCatalog, validate_extension


def _record(unit: str, artifact: str = "a" * 64) -> ReviewedRubric:
    return ReviewedRubric(
        AnswerRubric(artifact, unit, ("synthetic answer",)),
        "b" * 64,
        ("synthetic-question",),
        "Synthetic provisional review",
    )


def _catalog(*records: ReviewedRubric, snapshot: str = "c" * 64) -> RubricCatalog:
    return RubricCatalog(snapshot, "d" * 64, records)


def test_extension_preserves_exact_revision_identity():
    first = _record("one")
    second = _record("one", "e" * 64)
    new = _record("two")
    assert validate_extension(_catalog(first, second), _catalog(new, second, first)) == 1
    assert validate_extension(_catalog(first, second), _catalog(second, first)) == 0


def test_extension_rejects_removed_record():
    first = _record("one")
    with pytest.raises(ValueError, match="removed a rubric"):
        validate_extension(_catalog(first, _record("two")), _catalog(first))


@pytest.mark.parametrize("field", ["rubric", "prompt_sha256", "source_question_ids", "review_note"])
def test_extension_rejects_changed_record(field):
    first = _record("one")
    changes = {
        "rubric": replace(first.rubric, accepted=("another answer",)),
        "prompt_sha256": "f" * 64,
        "source_question_ids": ("different-question",),
        "review_note": "Different provenance",
    }
    with pytest.raises(ValueError, match="changed an existing rubric record"):
        validate_extension(_catalog(first), _catalog(replace(first, **{field: changes[field]})))


def test_extension_rejects_snapshot_mismatch():
    first = _record("one")
    with pytest.raises(ValueError, match="snapshot mismatch"):
        validate_extension(_catalog(first), _catalog(first, snapshot="f" * 64))


@pytest.mark.parametrize("duplicate_previous", [True, False])
def test_extension_rejects_duplicate_identity(duplicate_previous):
    first = _record("one")
    single, duplicate = _catalog(first), _catalog(first, first)
    previous, expanded = (duplicate, single) if duplicate_previous else (single, duplicate)
    with pytest.raises(ValueError, match="Duplicate unit rubric"):
        validate_extension(previous, expanded)
