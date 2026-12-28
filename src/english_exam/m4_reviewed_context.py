"""Owner-pinned opt-in contextual practice. Independent of unit review credit."""

import hashlib
import json
from dataclasses import dataclass

from english_exam.m4_assessment import AnswerRubric, normalize_fa
from english_exam.m4_context_catalog import RESOURCES, ContextEntry

VERSION = "context-practice-decisions-v1"


@dataclass(frozen=True)
class Reviewed:
    entry: ContextEntry
    rubric: AnswerRubric
    revision: str


def bind(entries, snapshot, raw, digest):
    """The owner-supplied digest is the trust anchor. No automatic promotion."""
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError("Review digest mismatch")
    data = json.loads(raw)
    if (
        data["version"] != VERSION
        or data["snapshot_sha256"] != snapshot
        or data["resources"] != {k: v[1] for k, v in RESOURCES.items()}
        or not isinstance(data["decisions"], list)
    ):
        raise ValueError("Stale contextual review")
    available = {e.unit.key: e for e in entries}
    seen = set()
    result = []
    for row in data["decisions"]:
        key = (row["artifact_sha256"], row["unit_id"])
        if (
            key in seen
            or key not in available
            or row["decision"] not in ("hold", "allow_private")
            or row["role"] != "owner"
            or any(
                not isinstance(row[k], str) or not row[k].strip()
                for k in ("reviewer", "rationale", "reviewed_at")
            )
        ):
            raise ValueError("Invalid or conflicting decision")
        seen.add(key)
        if row["decision"] == "hold":
            continue
        entry = available[key]
        if any(
            row[k] is not True
            for k in ("sense_checked", "examples_checked", "translations_checked", "rubric_checked")
        ) or not all(isinstance(row[k], list) for k in ("accepted", "known_incorrect")):
            raise ValueError("Incomplete review")
        rubric = AnswerRubric(*key, tuple(row["accepted"]), tuple(row["known_incorrect"]))
        if rubric.sha256 != row["rubric_sha256"]:
            raise ValueError("Stale contextual rubric")
        revision = hashlib.sha256(
            json.dumps([VERSION, snapshot, data["resources"], row], sort_keys=True).encode()
        ).hexdigest()
        result.append(Reviewed(entry, rubric, revision))
    return tuple(result)


def practice(items, store, learner, read, write, clock):
    """One optional recall. Failed or uncertain responses return after a day."""
    now = clock()
    latest = {rev: (outcome, at) for rev, outcome, at in store.context_attempts(learner)}
    due = []
    for item in items:
        if item.revision not in latest:
            due.append((1, 0, item))
            continue
        outcome, at = latest[item.revision]
        deadline = at + (3 if outcome == "matched" else 1) * 86400
        if deadline <= now:
            due.append((0, deadline, item))
    if not due:
        write("No contextual recall due.")
        return True
    fresh, _, item = min(due, key=lambda x: (x[0], x[1], x[2].entry.unit.key))
    from english_exam.m4_session_tools import tracked

    write = tracked(store, learner, write, clock, "reviewed_context", item.revision)
    row = item.entry.lesson
    write("New contextual practice" if fresh else "Delayed contextual recall")
    if fresh:
        write(row["study"])
        write(row["study_fa"])
        write(row["meaning_fa"])
    start, end = row["practice_span"]
    text = row["practice"]
    write(f"{text[:start]}[{text[start:end]}]{text[end:]}")
    while True:
        response = read("Meaning in Persian, :skip or :quit: ").strip()
        if response == ":quit":
            return False
        if response == ":skip":
            outcome = "abstained"
            break
        if not response.startswith(":") and normalize_fa(response):
            outcome = item.rubric.compare(response)
            break
    store.record_context_attempt(learner, item.revision, outcome, clock())
    write(
        {
            "matched": "Accepted wording.",
            "known_incorrect": "Reviewed mismatch for this sense.",
            "unknown": "Unassessed paraphrase. Compare with the intended sense.",
            "abstained": "No retrieval attempted.",
        }[outcome]
    )
    write(row["meaning_fa"])
    write(row["practice_fa"])
    return True
