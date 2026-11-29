"""Load a pinned, private, provisional meaning-rubric sidecar without database writes."""

import hashlib
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path

from english_exam.m4_assessment import AnswerRubric, Choice

CATALOG_VERSION = "meaning-rubrics-v1"


@dataclass(frozen=True)
class ReviewedRubric:
    rubric: AnswerRubric
    prompt_sha256: str
    source_question_ids: tuple[str, ...]
    review_note: str


@dataclass(frozen=True)
class RubricCatalog:
    snapshot_sha256: str
    catalog_sha256: str
    records: tuple[ReviewedRubric, ...]

    def find(self, artifact_sha256: str, unit_id: str) -> ReviewedRubric | None:
        return next(
            (
                item
                for item in self.records
                if (item.rubric.artifact_sha256, item.rubric.unit_id) == (artifact_sha256, unit_id)
            ),
            None,
        )


def _sha(blob: bytes) -> str:
    return hashlib.sha256(blob).hexdigest()


def _pinned_bytes(path: Path, expected: str) -> bytes:
    blob = Path(path).read_bytes()
    if _sha(blob) != expected:
        raise ValueError("File digest mismatch")
    return blob


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _fields(value, expected: set[str]) -> None:
    if not isinstance(value, dict) or set(value) != expected:
        raise ValueError("Invalid catalog fields")


def _text(value) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Expected nonempty text")
    return value


def _texts(value) -> tuple[str, ...]:
    if not isinstance(value, list):
        raise TypeError("Expected text list")
    return tuple(_text(item) for item in value)


def _record(con: sqlite3.Connection, value) -> ReviewedRubric:
    _fields(
        value,
        {
            "artifact_sha256",
            "unit_id",
            "prompt_sha256",
            "source_question_ids",
            "review_note",
            "accepted",
            "known_incorrect",
            "choices",
            "correct_choice_id",
            "rubric_sha256",
        },
    )
    artifact = _text(value["artifact_sha256"])
    unit = _text(value["unit_id"])
    rows = con.execute(
        "SELECT prompt, knowledge_sha256, concept_id FROM learning_unit "
        "WHERE artifact_sha256=? AND unit_id=? AND unit_type='MEANING_RECALL' "
        "AND review_eligibility='PRIVATE_PILOT_ONLY'",
        (artifact, unit),
    ).fetchall()
    if len(rows) != 1:
        raise ValueError("Unknown, gated or unsupported unit")
    prompt, knowledge, concept = rows[0]
    prompt_sha = _sha(_text(prompt).encode("utf-8"))
    if prompt_sha != value["prompt_sha256"]:
        raise ValueError("Prompt digest mismatch")
    anchors = tuple(
        row[0]
        for row in con.execute(
            "SELECT DISTINCT question_id FROM question_concept "
            "WHERE artifact_sha256=? AND concept_id=? ORDER BY question_id",
            (knowledge, concept),
        )
    )
    if not anchors or anchors != _texts(value["source_question_ids"]):
        raise ValueError("Source anchor mismatch")
    if not isinstance(value["choices"], list):
        raise TypeError("Expected choice list")
    choices = []
    for choice in value["choices"]:
        _fields(choice, {"choice_id", "text"})
        choices.append(Choice(_text(choice["choice_id"]), _text(choice["text"])))
    rubric = AnswerRubric(
        artifact,
        unit,
        _texts(value["accepted"]),
        _texts(value["known_incorrect"]),
        tuple(choices),
        value["correct_choice_id"],
    )
    if rubric.sha256 != value["rubric_sha256"]:
        raise ValueError("Rubric digest mismatch")
    return ReviewedRubric(rubric, prompt_sha, anchors, _text(value["review_note"]))


def load_catalog(
    path: Path,
    expected_catalog_sha256: str,
    content_path: Path,
    expected_snapshot_sha256: str,
) -> RubricCatalog:
    """All-or-nothing validation against the exact eligible local snapshot.

    The pin is a trusted caller input, not a signature or proof of semantic review.
    Only private assistant-provisional meaning rubrics are supported here.
    """
    blob = _pinned_bytes(path, expected_catalog_sha256)
    value = json.loads(blob, object_pairs_hook=_object)
    _fields(value, {"version", "snapshot_sha256", "review_status", "records"})
    if value["version"] != CATALOG_VERSION or value["review_status"] != "ASSISTANT_PROVISIONAL":
        raise ValueError("Unsupported catalog policy")
    if value["snapshot_sha256"] != expected_snapshot_sha256:
        raise ValueError("Snapshot revision mismatch")
    if not isinstance(value["records"], list) or not value["records"]:
        raise ValueError("Expected nonempty catalog")
    content_path = Path(content_path).resolve(strict=True)
    for suffix in ("-wal", "-shm", "-journal"):
        if Path(str(content_path) + suffix).exists():
            raise ValueError("Content snapshot must be checkpointed")
    content = _pinned_bytes(content_path, expected_snapshot_sha256)
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(content)
        con.execute("PRAGMA query_only=ON")
        records = tuple(_record(con, item) for item in value["records"])
    finally:
        con.close()
    keys = {(item.rubric.artifact_sha256, item.rubric.unit_id) for item in records}
    if len(keys) != len(records):
        raise ValueError("Duplicate unit rubric")
    return RubricCatalog(expected_snapshot_sha256, expected_catalog_sha256, records)


def validate_extension(previous: RubricCatalog, expanded: RubricCatalog) -> int:
    """Check a declared append-only revision of two already validated catalogs.

    Return the number of added records. This is a batch-audit policy, not a
    requirement for all future catalog revisions or evidence of semantic quality.
    """
    if previous.snapshot_sha256 != expanded.snapshot_sha256:
        raise ValueError("Catalog snapshot mismatch")

    def index(catalog: RubricCatalog) -> dict[tuple[str, str], ReviewedRubric]:
        records = {
            (item.rubric.artifact_sha256, item.rubric.unit_id): item for item in catalog.records
        }
        if len(records) != len(catalog.records):
            raise ValueError("Duplicate unit rubric")
        return records

    before, after = index(previous), index(expanded)
    if not before.keys() <= after.keys():
        raise ValueError("Append-only revision removed a rubric")
    if any(after[key] != record for key, record in before.items()):
        raise ValueError("Append-only revision changed an existing rubric record")
    return len(after) - len(before)
