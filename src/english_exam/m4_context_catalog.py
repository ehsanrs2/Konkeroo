"""Validate and bind provisional contextual activities to eligible practice units."""

from collections import Counter
from dataclasses import dataclass

from english_exam.m4_context_bank import _index, _span
from english_exam.m4_context_transfer import validate_probes
from english_exam.m4_events import UnitMetadata

PENDING = "ASSISTANT_FOLLOWUP_REVIEW_PENDING_OWNER"


def validate_pairs(bank, review, pin):
    if (
        bank["version"] != "context-lesson-bank-v1"
        or bank["status"] != "ASSISTANT_PROVISIONAL"
        or review["version"] != "context-lesson-followup-review-v1"
        or review["status"] != PENDING
        or review["bank_sha256"] != pin
        or review["snapshot_sha256"] != bank["snapshot_sha256"]
        or review["not_independent_validation"] is not True
        or review["no_runtime_or_grading_change"] is not True
    ):
        raise ValueError("Incompatible provisional review")
    keys = ("artifact_sha256", "unit_id")
    lessons = _index(bank["lessons"], keys)
    notes = _index(review["reviews"], keys)
    if (
        not lessons
        or lessons.keys() != notes.keys()
        or len(lessons) != bank["lesson_count"]
        or len(lessons) != review["lesson_count"]
        or len(lessons) != review["source_anchor_checks_passed"]
        or len(lessons) > bank["eligible_units"]
    ):
        raise ValueError("Incomplete review coverage")
    counts = Counter((row["study"], row["practice"]) for row in lessons.values())
    if (
        len(counts) != review["unique_sentence_pairs"]
        or len({row["target"] for row in lessons.values()}) != bank["distinct_targets"]
        or sum(row["morphology"] is not None for row in lessons.values())
        != bank["morphology_count"]
    ):
        raise ValueError("Inconsistent lesson totals")
    for key, row in lessons.items():
        note = notes[key]
        if (
            row["origin"] != "AUTHORED_PROVISIONAL"
            or note["status"] != PENDING
            or note["target"] != row["target"]
            or note["source_question_id"] != row["source_question_id"]
            or note["source_kind"] != row["source_span"]["kind"]
            or not note["note_fa"].strip()
            or row["study"].strip().lower() == row["practice"].strip().lower()
        ):
            raise ValueError("Inconsistent lesson review")
        for stage in ("study", "practice"):
            if _span(row[stage], row["target"]) != row[f"{stage}_span"]:
                raise ValueError("Target span mismatch")
            if not row[f"{stage}_fa"].strip():
                raise ValueError("Missing translation")
        changes = note["proposed_text_changes"]
        if not isinstance(changes, dict) or set(changes) - {"study_fa", "practice_fa"}:
            raise ValueError("Only translation proposals supported")
        if any(not isinstance(value, str) or not value.strip() for value in changes.values()):
            raise ValueError("Invalid translation proposal")
        if row["morphology_status"] == "reviewed_step":
            if row["morphology"]["form"] != row["target"]:
                raise ValueError("Morphology target mismatch")
            if row["morphology"]["position"] not in ("prefix", "suffix"):
                raise ValueError("Invalid affix position")
        elif row["morphology_status"] != "unresolved" or row["morphology"] is not None:
            raise ValueError("Invalid morphology status")
        yield row, note, counts[(row["study"], row["practice"])] > 1


@dataclass(frozen=True)
class ContextEntry:
    unit: UnitMetadata
    lesson: dict
    review: dict
    repeated: bool
    transfer: dict | None


def bind_context_catalog(
    bank: dict,
    review: dict,
    bank_pin: str,
    *,
    snapshot: str,
    units: tuple[UnitMetadata, ...],
    transfer: dict | None = None,
) -> tuple[ContextEntry, ...]:
    """Bind pinned preview inputs to the exact snapshot and eligible unit keys."""
    if bank["snapshot_sha256"] != snapshot or bank["eligible_units"] != len(units):
        raise ValueError("Context bank and eligible snapshot differ")
    eligible = {unit.key: unit for unit in units}
    probes = {} if transfer is None else validate_probes(bank, transfer, bank_pin)
    entries = []
    for lesson, note, repeated in validate_pairs(bank, review, bank_pin):
        key = (lesson["artifact_sha256"], lesson["unit_id"])
        unit = eligible.get(key)
        if unit is None:
            raise ValueError("Context lesson lacks an eligible practice unit")
        entries.append(ContextEntry(unit, lesson, note, repeated, probes.get(key)))
    return tuple(entries)
