"""Observed typed outcomes after a gap between committed reviews of the same unit."""

from dataclasses import dataclass

from english_exam.m4_events import LearnerEvent
from english_exam.m4_evidence import RecordedEvidence


@dataclass(frozen=True)
class DelayedRecall:
    matched: int
    known_incorrect: int
    unknown: int
    ungraded: int


def delayed_recall(
    history: tuple[LearnerEvent, ...], records: tuple[RecordedEvidence, ...]
) -> DelayedRecall:
    """Use store replay order. A legacy or mental review also resets the observed gap."""
    outcomes = {r.event: r.evidence.typed_match for r in records}
    previous = {}
    counts = dict.fromkeys(("matched", "known_incorrect", "unknown", "ungraded"), 0)
    for event in history:
        unit = (event.learner_id, event.snapshot_sha256, event.artifact_sha256, event.unit_id)
        last = previous.get(unit)
        if last is not None and event.occurred_at - last >= 86400:
            counts[outcomes.get(event) or "ungraded"] += 1
        previous[unit] = event.occurred_at
    return DelayedRecall(**counts)
