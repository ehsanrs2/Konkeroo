"""Prepare bounded private authoring packets, not approved contextual lessons."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from english_exam.m4_context_bank import _index, _load, _read, _source

VERSION = "context-authoring-packet-v1"
MAX_LIMIT = 20
KEYS = ("artifact_sha256", "unit_id")
MISSING = {"outside_scope", "non_surface_label", "unobserved_surface", "ambiguous_or_unlinked"}


def _inputs(units, bank, pin, unit_pin):
    if (
        units["version"] != "unit-lexical-candidates-v1"
        or bank["version"] != "context-lesson-bank-v1"
        or bank["status"] != "ASSISTANT_PROVISIONAL"
        or units["snapshot_sha256"] != pin
        or bank["snapshot_sha256"] != pin
        or bank["unit_profile_sha256"] != unit_pin
    ):
        raise ValueError("Incompatible authoring inputs")
    rows = _index(units["units"], KEYS)
    existing = _index(bank["lessons"], KEYS)
    if (
        not rows
        or len(rows) != units["eligible_units"]
        or len(rows) != bank["eligible_units"]
        or len(existing) != bank["lesson_count"]
        or not existing.keys() <= rows.keys()
    ):
        raise ValueError("Invalid authoring coverage")
    for row in rows.values():
        if type(row["source_count"]) is not int or row["source_count"] < 0:
            raise ValueError("Invalid source count")
        feature = row["surface_features"]
        status = row["status"]
        if status in MISSING and feature is None:
            continue
        if (
            status != "exact_label_candidate"
            or row["kind"] != "vocabulary"
            or row["unit_type"] != "MEANING_RECALL"
            or not isinstance(feature, dict)
            or feature["category"] != "content_candidate"
            or feature["candidate_clusters"] != [row["cluster_id"]]
        ):
            raise ValueError("Invalid lexical candidate")
    counts = Counter(row["status"] for row in rows.values())
    if dict(counts) != units["status_counts"]:
        raise ValueError("Inconsistent lexical status counts")
    for key, lesson in existing.items():
        row = rows[key]
        if (
            row["status"] != "exact_label_candidate"
            or row["surface_features"]["token"] != lesson["target"]
            or row["cluster_id"] != lesson["cluster_id"]
            or row["prompt_sha256"] != lesson["prompt_sha256"]
            or lesson["origin"] != "AUTHORED_PROVISIONAL"
        ):
            raise ValueError("Existing lesson identity mismatch")
    return rows, existing


def _metadata(con, key, row, units):
    actual = con.execute(
        """
        SELECT p.prompt, p.knowledge_sha256, p.concept_id, c.label_en,
               c.meaning_fa, s.cluster_id
        FROM learning_unit_prompt p JOIN learning_unit u USING (artifact_sha256, unit_id)
        JOIN language_concept c ON c.artifact_sha256=p.knowledge_sha256
            AND c.concept_id=p.concept_id
        JOIN concept_cluster_member m ON m.knowledge_sha256=u.knowledge_sha256
            AND m.concept_id=u.concept_id
        JOIN sense_review_mapping s ON s.prior_audit_sha256=m.audit_sha256
            AND s.prior_cluster_id=m.cluster_id
        WHERE p.artifact_sha256=? AND p.unit_id=?
          AND p.review_eligibility='PRIVATE_PILOT_ONLY'
          AND u.review_eligibility='PRIVATE_PILOT_ONLY'
          AND p.unit_type='MEANING_RECALL' AND u.unit_type='MEANING_RECALL'
          AND c.kind='vocabulary' AND s.review_sha256=? AND m.audit_sha256=?
        """,
        (*key, units["review_sha256"], units["audit_sha256"]),
    ).fetchall()
    if len(actual) != 1:
        raise ValueError("Invalid eligible authoring mapping")
    prompt, knowledge, concept, label, meaning, cluster = actual[0]
    target = row["surface_features"]["token"]
    if (
        hashlib.sha256(prompt.encode()).hexdigest() != row["prompt_sha256"]
        or label.lower() != target
        or cluster != row["cluster_id"]
        or not isinstance(meaning, str)
        or not meaning.strip()
    ):
        raise ValueError("Authoring metadata mismatch")
    return (knowledge, concept), target, meaning


def _anchor(con, identity, target):
    links = con.execute(
        """
        SELECT DISTINCT qc.question_id, qc.source_ref, q.stem
        FROM question_concept qc JOIN exam_question q USING (question_id)
        WHERE qc.artifact_sha256=? AND qc.concept_id=?
          AND qc.derivation='SOURCE_ANCHORED_CONCEPT'
          AND qc.source_kind IN ('stem','option')
          AND q.content_review_status='OWNER_CONFIRMED_TRANSCRIPTION'
        ORDER BY qc.question_id, qc.source_ref, q.stem
        """,
        identity,
    ).fetchall()
    for question, ref, stem in links:
        candidate = {"source_question_id": question, "source_ref": ref, "target": target}
        try:
            span = _source(con, identity, candidate)
        except ValueError:
            continue
        return {**candidate, "source_span": span, "source_stem": stem}
    return None


def packet(content, pin, unit_path, unit_pin, bank_path, bank_pin, *, limit=MAX_LIMIT):
    """Select an authoring batch; no lesson or POS is generated."""
    if type(limit) is not int or not 1 <= limit <= MAX_LIMIT:
        raise ValueError("Invalid authoring batch limit")
    units = _load(unit_path, unit_pin)
    bank = _load(bank_path, bank_pin)
    rows, existing = _inputs(units, bank, pin, unit_pin)
    targets = {lesson["target"] for lesson in existing.values()}
    counts = Counter()
    selected = []
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(_read(content, pin))
        con.execute("PRAGMA query_only=ON")
        if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Content integrity failure")
        if con.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Content foreign key failure")
        eligible = con.execute(
            """
            SELECT p.artifact_sha256, p.unit_id
            FROM learning_unit_prompt p JOIN learning_unit u USING (artifact_sha256, unit_id)
            WHERE p.review_eligibility='PRIVATE_PILOT_ONLY'
              AND u.review_eligibility='PRIVATE_PILOT_ONLY'
            """
        ).fetchall()
        if len(eligible) != len(rows) or set(eligible) != set(rows):
            raise ValueError("Eligible identity mismatch")
        for key in sorted(rows, key=lambda key: (-rows[key]["source_count"], key)):
            row = rows[key]
            if key in existing:
                counts["existing_lesson"] += 1
                continue
            if row["status"] != "exact_label_candidate":
                counts[row["status"]] += 1
                continue
            identity, target, meaning = _metadata(con, key, row, units)
            if target in targets:
                counts["target_already_represented"] += 1
                continue
            if len(selected) >= limit:
                counts["deferred_batch_limit"] += 1
                continue
            anchor = _anchor(con, identity, target)
            if anchor is None:
                counts["no_valid_stem_or_option_anchor"] += 1
                continue
            targets.add(target)
            counts["selected_for_authoring"] += 1
            selected.append(
                {
                    **{field: row[field] for field in (*KEYS, "cluster_id", "prompt_sha256")},
                    **anchor,
                    "meaning_fa": meaning,
                    "source_count": row["source_count"],
                    "status": "NEEDS_AUTHORING_AND_REVIEW",
                }
            )
    finally:
        con.close()
    return {
        "version": VERSION,
        "status": "AUTHORING_ONLY",
        "snapshot_sha256": pin,
        "unit_profile_sha256": unit_pin,
        "bank_sha256": bank_pin,
        "eligible_units": len(rows),
        "limit": limit,
        "dispositions": dict(sorted(counts.items())),
        "candidates": selected,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "unit-profile", "bank"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--limit", type=int, default=MAX_LIMIT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = packet(
            args.content,
            args.content_sha256,
            args.unit_profile,
            args.unit_profile_sha256,
            args.bank,
            args.bank_sha256,
            limit=args.limit,
        )
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(f"Authoring packet failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private authoring candidates: {len(result['candidates'])}; no lessons created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
