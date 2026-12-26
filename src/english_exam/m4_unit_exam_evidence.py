"""Build source-question evidence for exact eligible learning-unit revisions."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from pathlib import Path

VERSION = "unit-exam-evidence-v1"
SECTIONS = {"vocabulary", "cloze", "reading"}
QUESTION_STATES = {"PENDING_OWNER_REVIEW", "OWNER_CONFIRMED_TRANSCRIPTION"}


def _encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def build_profile(content: Path, content_sha256: str, review_sha256: str, audit_sha256: str):
    """Keep exact source question identifiers and review states; never copy stems."""
    blob = Path(content).read_bytes()
    if hashlib.sha256(blob).hexdigest() != content_sha256:
        raise ValueError("Content snapshot digest mismatch")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(blob)
        con.execute("PRAGMA query_only=ON")
        eligible = con.execute(
            """
            SELECT u.artifact_sha256, u.unit_id, u.knowledge_sha256, u.concept_id,
                   p.unit_type
            FROM learning_unit u
            JOIN learning_unit_prompt p USING (artifact_sha256, unit_id)
            JOIN concept_cluster_member m
              ON m.knowledge_sha256=u.knowledge_sha256 AND m.concept_id=u.concept_id
            JOIN sense_review_mapping s
              ON s.prior_audit_sha256=m.audit_sha256 AND s.prior_cluster_id=m.cluster_id
            JOIN sense_review_cluster c
              ON c.review_sha256=s.review_sha256 AND c.cluster_id=s.cluster_id
            WHERE u.review_eligibility='PRIVATE_PILOT_ONLY'
              AND p.review_eligibility='PRIVATE_PILOT_ONLY'
              AND s.review_sha256=? AND s.prior_audit_sha256=?
            ORDER BY u.artifact_sha256, u.unit_id
            """,
            (review_sha256, audit_sha256),
        ).fetchall()
        if not eligible or len({row[:2] for row in eligible}) != len(eligible):
            raise ValueError("Missing or duplicate eligible unit mapping")
        anchors = con.execute(
            """
            SELECT u.artifact_sha256, u.unit_id, q.question_id, q.year, q.section,
                   qc.source_kind, q.content_review_status
            FROM learning_unit u
            JOIN learning_unit_prompt p USING (artifact_sha256, unit_id)
            JOIN concept_cluster_member m
              ON m.knowledge_sha256=u.knowledge_sha256 AND m.concept_id=u.concept_id
            JOIN sense_review_mapping s
              ON s.prior_audit_sha256=m.audit_sha256 AND s.prior_cluster_id=m.cluster_id
            JOIN sense_review_cluster c
              ON c.review_sha256=s.review_sha256 AND c.cluster_id=s.cluster_id
            JOIN question_concept qc
              ON qc.artifact_sha256=u.knowledge_sha256
             AND qc.concept_id=u.concept_id
             AND qc.derivation='SOURCE_ANCHORED_CONCEPT'
            JOIN exam_question q ON q.question_id=qc.question_id
            WHERE u.review_eligibility='PRIVATE_PILOT_ONLY'
              AND p.review_eligibility='PRIVATE_PILOT_ONLY'
              AND s.review_sha256=? AND s.prior_audit_sha256=?
            ORDER BY u.artifact_sha256, u.unit_id, q.year, q.question_number, qc.source_kind
            """,
            (review_sha256, audit_sha256),
        ).fetchall()
    finally:
        con.close()

    by_unit = {}
    for artifact, unit, qid, year, section, source_kind, review_status in anchors:
        ref = {
            "question_id": qid,
            "year": year,
            "section": section,
            "source_kind": source_kind,
            "question_review_status": review_status,
        }
        rows = by_unit.setdefault((artifact, unit), {})
        previous = rows.get(qid)
        if previous is not None and previous != ref:
            raise ValueError("Conflicting source-question evidence")
        rows[qid] = ref

    units = []
    for artifact, unit, knowledge, concept, unit_type in eligible:
        evidence = sorted(
            by_unit.get((artifact, unit), {}).values(),
            key=lambda row: (row["year"], row["question_id"]),
        )
        years = Counter(str(row["year"]) for row in evidence)
        sections = Counter(row["section"] for row in evidence)
        units.append(
            {
                "artifact_sha256": artifact,
                "unit_id": unit,
                "knowledge_sha256": knowledge,
                "concept_id": concept,
                "unit_type": unit_type,
                "source_question_count": len(evidence),
                "year_counts": dict(sorted(years.items())),
                "section_counts": dict(sorted(sections.items())),
                "source_questions": evidence,
            }
        )
    return {
        "version": VERSION,
        "snapshot_sha256": content_sha256,
        "review_sha256": review_sha256,
        "audit_sha256": audit_sha256,
        "eligible_units": len(units),
        "units_with_source_questions": sum(bool(row["source_questions"]) for row in units),
        "source_question_links": sum(row["source_question_count"] for row in units),
        "units": units,
        "scope": "Exact source-anchored concept/question links only; not a semantic priority or approval judgment.",
    }


def validate_profile(profile, snapshot_sha256, review_sha256, audit_sha256, expected_keys):
    """Check profile identity, complete catalog coverage and aggregate consistency."""
    if (
        profile.get("version") != VERSION
        or profile.get("snapshot_sha256") != snapshot_sha256
        or profile.get("review_sha256") != review_sha256
        or profile.get("audit_sha256") != audit_sha256
    ):
        raise ValueError("Exam evidence profile pins do not match the learner catalog")
    rows = profile.get("units")
    if not isinstance(rows, list) or len(rows) != profile.get("eligible_units"):
        raise ValueError("Invalid exam evidence profile rows")
    actual_keys = set()
    linked_units = 0
    total_links = 0
    for row in rows:
        if not isinstance(row, dict):
            raise TypeError("Invalid unit evidence record")
        key = (row.get("artifact_sha256"), row.get("unit_id"))
        if key in actual_keys:
            raise ValueError("Duplicate exam evidence unit")
        actual_keys.add(key)
        evidence = row.get("source_questions")
        if not isinstance(evidence, list):
            raise TypeError("Invalid source question list")
        question_ids = set()
        for item in evidence:
            if not isinstance(item, dict):
                raise TypeError("Invalid source question evidence record")
            qid = item.get("question_id")
            if (
                not isinstance(qid, str)
                or not qid
                or qid in question_ids
                or type(item.get("year")) is not int
                or item["year"] < 1
                or item.get("section") not in SECTIONS
                or item.get("source_kind") not in {"stem", "option", "passage"}
                or item.get("question_review_status") not in QUESTION_STATES
            ):
                raise ValueError("Invalid source question evidence")
            question_ids.add(qid)
        years = dict(sorted(Counter(str(row["year"]) for row in evidence).items()))
        sections = dict(sorted(Counter(row["section"] for row in evidence).items()))
        if (
            row.get("source_question_count") != len(evidence)
            or row.get("year_counts") != years
            or row.get("section_counts") != sections
        ):
            raise ValueError("Source evidence aggregates disagree")
        linked_units += bool(evidence)
        total_links += len(evidence)
    if actual_keys != set(expected_keys):
        raise ValueError("Exam evidence profile does not cover the exact eligible catalog")
    if (
        profile.get("units_with_source_questions") != linked_units
        or profile.get("source_question_links") != total_links
    ):
        raise ValueError("Exam evidence profile summary disagrees")
    return {key: row for row in rows for key in [(row["artifact_sha256"], row["unit_id"])]}


def curriculum_features(profile, units, store):
    """Bind the optional curriculum extension to live eligible prompts and rubrics."""
    from dataclasses import asdict

    if (
        profile["catalog_version"]
        not in (
            "private-curriculum-v1",
            "private-curriculum-v2",
            "private-curriculum-v3",
            "private-curriculum-v4",
            "private-curriculum-v5",
        )
        or profile["rubric_sha256"] != store.catalog_sha256
    ):
        raise ValueError("Curriculum revision mismatch")
    expected = {unit.key: asdict(unit) for unit in units}
    result = {}
    seen = set()
    for row in profile["units"]:
        key = row["artifact_sha256"], row["unit_id"]
        item = row["curriculum"]
        assessment = "provisional_rubric" if store.has_rubric(*key) else "self_rating"
        if (
            key in seen
            or key not in expected
            or item["eligibility"] != "PRIVATE_PILOT_ONLY"
            or item["assessment"] != assessment
            or any(item[k] != v for k, v in expected[key].items())
        ):
            raise ValueError("Curriculum unit mismatch")
        seen.add(key)
        if item["status"] == "exact_label_candidate":
            result[key] = item["surface_features"]
    if seen != set(expected):
        raise ValueError("Incomplete curriculum")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    parser.add_argument("--content-sha256", required=True)
    parser.add_argument("--review-sha256", required=True)
    parser.add_argument("--audit-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        report = build_profile(
            args.content, args.content_sha256, args.review_sha256, args.audit_sha256
        )
        data = _encoded(report)
        fd = os.open(args.output, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Unit exam evidence failed ({type(exc).__name__}). Check pins.\n")
        return 1
    print(
        json.dumps(
            {
                key: report[key]
                for key in (
                    "eligible_units",
                    "units_with_source_questions",
                    "source_question_links",
                )
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
