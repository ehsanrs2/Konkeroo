"""Private surface-feature candidates for exact eligible learning-unit revisions."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from pathlib import Path

from english_exam.m4_corpus_profile import tokens
from english_exam.m4_lexical_profile import lexical_profile

VERSION = "unit-lexical-candidates-v1"


def _json_bytes(value: dict) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")


def unit_profile(content: Path, pin: str, review: str, audit: str, lexical_pin: str) -> dict:
    source = lexical_profile(content, pin, review, audit)
    if hashlib.sha256(_json_bytes(source)).hexdigest() != lexical_pin:
        raise ValueError("Lexical profile digest mismatch")
    by_word = {row["token"]: row for row in source["tokens"]}
    blob = content.read_bytes()
    if hashlib.sha256(blob).hexdigest() != pin:
        raise ValueError("Content digest mismatch")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(blob)
        con.execute("PRAGMA query_only=ON")
        expected = con.execute(
            "SELECT artifact_sha256, unit_id FROM learning_unit_prompt "
            "WHERE review_eligibility='PRIVATE_PILOT_ONLY' ORDER BY artifact_sha256, unit_id"
        ).fetchall()
        rows = con.execute(
            """
            SELECT u.artifact_sha256, u.unit_id, c.cluster_id, c.kind, c.label_en,
                   c.source_anchored_question_count, p.unit_type, p.prompt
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
    if not expected or len(set(expected)) != len(expected) or [r[:2] for r in rows] != expected:
        raise ValueError("Incomplete or duplicate eligible mapping")
    result = []
    counts = Counter()
    matched = set()
    for artifact, unit, cluster, kind, label, count, unit_type, prompt in rows:
        if type(count) is not int or count < 0 or not isinstance(prompt, str) or not prompt.strip():
            raise ValueError("Invalid unit metadata")
        if not isinstance(label, str) or not label.strip():
            raise ValueError("Invalid cluster label")
        word = label.lower().replace("’", "'")
        features = None
        if kind != "vocabulary" or unit_type != "MEANING_RECALL":
            status = "outside_scope"
        elif tokens(word) != [word]:
            status = "non_surface_label"
        elif word not in by_word:
            status = "unobserved_surface"
        elif (
            by_word[word]["category"] != "content_candidate"
            or by_word[word]["candidate_clusters"] != [cluster]
        ):
            status = "ambiguous_or_unlinked"
        else:
            status = "exact_label_candidate"
            features = by_word[word]
            matched.add(word)
        counts[status] += 1
        result.append(
            {
                "artifact_sha256": artifact,
                "unit_id": unit,
                "cluster_id": cluster,
                "kind": kind,
                "unit_type": unit_type,
                "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
                "source_count": count,
                "status": status,
                "surface_features": features,
            }
        )
    return {
        "version": VERSION,
        "snapshot_sha256": pin,
        "review_sha256": review,
        "audit_sha256": audit,
        "lexical_profile_sha256": lexical_pin,
        "eligible_units": len(result),
        "matched_surface_types": len(matched),
        "status_counts": dict(sorted(counts.items())),
        "units": result,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    for name in ("content", "review", "audit", "lexical-profile"):
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = unit_profile(
            args.content,
            args.content_sha256,
            args.review_sha256,
            args.audit_sha256,
            args.lexical_profile_sha256,
        )
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as output:
            output.write(_json_bytes(result))
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Unit lexical profile failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(f"Private lexical candidates for {result['eligible_units']} units; no ranking.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
