"""Compare a pinned external headword inventory without importing learning units."""

import argparse
import hashlib
import os
import sqlite3
import sys
from collections import defaultdict
from pathlib import Path

from english_exam.m4_context_authoring import _inputs
from english_exam.m4_context_bank import _load, _read
from english_exam.m4_corpus_profile import profile, tokens
from english_exam.m4_unit_lexical_profile import _json_bytes, unit_profile

VERSION = "supplemental-overlap-v1"


def _headwords(source):
    fields = {"version", "source_id", "revision", "rights_status", "headwords"}
    if (
        set(source) != fields
        or source["version"] != "supplemental-headwords-v1"
        or source["rights_status"] not in ("UNVERIFIED", "LOCAL_ANALYSIS_REVIEWED")
        or any(
            not isinstance(source[key], str) or not source[key].strip()
            for key in ("source_id", "revision")
        )
        or not isinstance(source["headwords"], list)
        or not source["headwords"]
    ):
        raise ValueError("Invalid source inventory")
    words = set()
    for raw in source["headwords"]:
        if not isinstance(raw, str):
            raise TypeError("Expected headword string")
        word = raw.lower().replace("’", "'")
        if tokens(word) != [word] or word in words:
            raise ValueError("Expected unique single-token headwords")
        words.add(word)
    return words


def _eligible_labels(content, pin, review, audit, units):
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(_read(content, pin))
        con.execute("PRAGMA query_only=ON")
        rows = con.execute(
            """
            SELECT u.artifact_sha256, u.unit_id, c.cluster_id, c.kind, c.label_en,
                   p.unit_type, p.prompt
            FROM learning_unit u
            JOIN learning_unit_prompt p USING (artifact_sha256, unit_id)
            JOIN concept_cluster_member m
              ON m.knowledge_sha256=u.knowledge_sha256 AND m.concept_id=u.concept_id
            JOIN sense_review_mapping s
              ON s.prior_audit_sha256=m.audit_sha256 AND s.prior_cluster_id=m.cluster_id
            JOIN sense_review_cluster c
              ON c.review_sha256=s.review_sha256 AND c.cluster_id=s.cluster_id
            WHERE p.review_eligibility='PRIVATE_PILOT_ONLY'
              AND u.review_eligibility='PRIVATE_PILOT_ONLY'
              AND s.review_sha256=? AND m.audit_sha256=?
            ORDER BY u.artifact_sha256, u.unit_id
            """,
            (review, audit),
        ).fetchall()
    finally:
        con.close()
    if [row[:2] for row in rows] != [
        (row["artifact_sha256"], row["unit_id"]) for row in units["units"]
    ]:
        raise ValueError("Incomplete eligible mapping")
    labels = defaultdict(list)
    for row, meta in zip(rows, units["units"], strict=True):
        artifact, unit, cluster, kind, label, unit_type, prompt = row
        if (
            cluster != meta["cluster_id"]
            or kind != meta["kind"]
            or unit_type != meta["unit_type"]
            or hashlib.sha256(prompt.encode()).hexdigest() != meta["prompt_sha256"]
        ):
            raise ValueError("Inconsistent eligible mapping")
        word = label.lower().replace("’", "'")
        if kind == "vocabulary" and unit_type == "MEANING_RECALL" and tokens(word) == [word]:
            labels[word].append((artifact, unit, cluster, meta["status"]))
    return labels


def _counts(words, surface, labels, existing):
    observed = words & surface.keys()
    eligible = words & labels.keys()
    linked = observed & eligible
    targets = words & {row["target"] for row in existing.values()}
    candidates = {
        word for word in eligible if any(row[3] == "exact_label_candidate" for row in labels[word])
    }
    return {
        "headwords": len(words),
        "observed": len(observed),
        "unobserved": len(words - observed),
        "occurrences": sum(surface[word]["count"] for word in observed),
        "multiple_years": sum(surface[word]["year_range"] > 1 for word in observed),
        "role_overlap": {
            role: sum(
                any(key.endswith(":" + role) for key in surface[word]["role_counts"])
                for word in observed
            )
            for role in ("stem", "option", "passage")
        },
        "eligible_labels": len(eligible),
        "eligible_revisions": sum(len(labels[word]) for word in eligible),
        "multiple_cluster_labels": sum(
            len({row[2] for row in labels[word]}) > 1 for word in eligible
        ),
        "exact_candidate_labels": len(candidates),
        "existing_bank_targets": len(targets),
        "observed_and_eligible": len(linked),
        "observed_and_eligible_outside_bank": len(linked - targets),
        "observed_without_eligible_label": len(observed - eligible),
        "eligible_without_observation": len(eligible - observed),
        "neither": len(words - (observed | eligible)),
    }


def audit(
    content,
    pin,
    review,
    audit_pin,
    lexical_pin,
    unit_pin,
    bank_path,
    bank_pin,
    source_path,
    source_pin,
):
    """Produce aggregate descriptive counts, not a curriculum or a rights decision."""
    source = _load(source_path, source_pin)
    words = _headwords(source)
    units = unit_profile(content, pin, review, audit_pin, lexical_pin)
    if hashlib.sha256(_json_bytes(units)).hexdigest() != unit_pin:
        raise ValueError("Unit profile digest mismatch")
    _, existing = _inputs(units, _load(bank_path, bank_pin), pin, unit_pin)
    labels = _eligible_labels(content, pin, review, audit_pin, units)
    surface = {row["token"]: row for row in profile(content, pin)["tokens"]}
    return {
        "version": VERSION,
        "status": "DESCRIPTIVE_ONLY",
        "snapshot_sha256": pin,
        "lexical_profile_sha256": lexical_pin,
        "unit_profile_sha256": unit_pin,
        "bank_sha256": bank_pin,
        "source_sha256": source_pin,
        "source_id": source["source_id"],
        "source_revision": source["revision"],
        "declared_rights_status": source["rights_status"],
        "counts": _counts(words, surface, labels, existing),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "bank", "source"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    for name in ("content", "review", "audit", "lexical-profile", "unit-profile", "bank", "source"):
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = audit(
            args.content,
            args.content_sha256,
            args.review_sha256,
            args.audit_sha256,
            args.lexical_profile_sha256,
            args.unit_profile_sha256,
            args.bank,
            args.bank_sha256,
            args.source,
            args.source_sha256,
        )
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(_json_bytes(result))
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(f"Supplemental audit failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(f"Compared {result['counts']['headwords']} headwords; descriptive only.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
