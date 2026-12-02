"""Conservative surface-type teaching candidates, not contextual POS or ranking."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

from english_exam.m4_corpus_profile import profile, tokens

VERSION = "lexical-candidates-v1"
# General English policy lists, independent of exam frequencies. Type-level hints only.
FUNCTION = frozenset(
    {
        "the",
        "a",
        "an",
        "of",
        "to",
        "and",
        "in",
        "is",
        "are",
        "be",
        "it",
        "which",
        "with",
        "by",
        "on",
        "from",
        "was",
        "they",
        "their",
        "its",
        "at",
        "were",
        "been",
        "them",
        "we",
        "he",
        "his",
        "who",
        "your",
        "you",
        "our",
        "ours",
        "my",
        "mine",
        "she",
        "her",
        "hers",
        "us",
        "me",
        "him",
        "whom",
        "whose",
        "themselves",
        "ourselves",
        "itself",
        "myself",
        "yourself",
        "yourselves",
        "himself",
        "herself",
        "theirs",
        "unto",
    }
)
LOGICAL = frozenset(
    {
        "however",
        "although",
        "though",
        "because",
        "unless",
        "despite",
        "whereas",
        "nevertheless",
        "nonetheless",
        "therefore",
        "thus",
        "consequently",
        "hence",
        "moreover",
        "furthermore",
        "otherwise",
        "instead",
        "neither",
        "nor",
        "not",
        "never",
        "without",
        "albeit",
        "notwithstanding",
        "regardless",
    }
)
AMBIGUOUS = frozenset(
    {
        "that",
        "as",
        "for",
        "can",
        "may",
        "will",
        "might",
        "must",
        "shall",
        "should",
        "could",
        "would",
        "have",
        "has",
        "had",
        "do",
        "does",
        "did",
        "done",
        "being",
        "am",
        "or",
        "but",
        "all",
        "more",
        "most",
        "such",
        "what",
        "than",
        "many",
        "only",
        "no",
        "use",
        "one",
        "first",
        "some",
        "other",
        "these",
        "this",
        "there",
        "i",
        "so",
        "between",
        "into",
        "while",
        "if",
        "when",
        "after",
        "before",
        "since",
        "until",
        "yet",
        "then",
        "still",
        "also",
        "even",
        "whether",
        "both",
        "either",
        "any",
        "each",
        "much",
        "less",
        "least",
        "few",
        "little",
        "enough",
        "above",
        "below",
        "over",
        "under",
        "through",
        "about",
        "around",
        "down",
        "up",
        "out",
        "off",
        "against",
        "within",
        "during",
        "across",
        "like",
        "well",
        "right",
        "left",
        "just",
        "once",
        "back",
        "past",
        "present",
        "following",
        "according",
        "provided",
        "given",
        "certain",
        "rather",
        "same",
        "now",
        "how",
        "where",
        "why",
    }
)

LOGICAL_AMBIGUOUS = frozenset(
    {
        "if",
        "when",
        "while",
        "since",
        "until",
        "yet",
        "then",
        "still",
        "also",
        "even",
        "whether",
        "both",
        "either",
        "no",
        "only",
        "but",
        "or",
        "as",
    }
)


def classify(word: str, clusters: tuple[str, ...]) -> str:
    """Keep collisions and multiple provisional clusters visible for review."""
    if word in AMBIGUOUS or len(clusters) > 1:
        return "ambiguous"
    if clusters and (word in FUNCTION or word in LOGICAL):
        return "ambiguous"
    if word in LOGICAL:
        return "logical_candidate"
    if word in FUNCTION:
        return "function_candidate"
    if clusters:
        return "content_candidate"
    return "unclassified"


def _links(content: Path, pin: str, review: str, audit: str) -> dict[str, tuple[str, ...]]:
    blob = content.read_bytes()
    if hashlib.sha256(blob).hexdigest() != pin:
        raise ValueError("Content digest mismatch")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(blob)
        con.execute("PRAGMA query_only=ON")
        expected = con.execute(
            "SELECT artifact_sha256, unit_id FROM learning_unit "
            "WHERE review_eligibility='PRIVATE_PILOT_ONLY' ORDER BY artifact_sha256, unit_id"
        ).fetchall()
        rows = con.execute(
            """
            SELECT u.artifact_sha256, u.unit_id, c.cluster_id, c.kind, c.label_en, u.unit_type
            FROM learning_unit u
            JOIN concept_cluster_member m
              ON m.knowledge_sha256=u.knowledge_sha256 AND m.concept_id=u.concept_id
            JOIN sense_review_mapping s
              ON s.prior_audit_sha256=m.audit_sha256 AND s.prior_cluster_id=m.cluster_id
            JOIN sense_review_cluster c
              ON c.review_sha256=s.review_sha256 AND c.cluster_id=s.cluster_id
            WHERE u.review_eligibility='PRIVATE_PILOT_ONLY'
              AND s.review_sha256=? AND m.audit_sha256=?
            ORDER BY u.artifact_sha256, u.unit_id
            """,
            (review, audit),
        ).fetchall()
    finally:
        con.close()
    if not expected or [row[:2] for row in rows] != expected:
        raise ValueError("Incomplete or duplicate cluster mapping")
    linked = defaultdict(set)
    for _, _, cluster, kind, label, unit_type in rows:
        if kind == "vocabulary" and unit_type == "MEANING_RECALL":
            if not isinstance(label, str) or not label.strip():
                raise ValueError("Invalid vocabulary label")
            normalized = label.lower().replace("’", "'")
            if tokens(normalized) == [normalized]:
                linked[normalized].add(cluster)
    return {word: tuple(sorted(ids)) for word, ids in linked.items()}


def lexical_profile(content: Path, pin: str, review: str, audit: str) -> dict:
    source = profile(content, pin)
    links = _links(content, pin, review, audit)
    rows = []
    types = Counter()
    occurrences = Counter()
    for item in source["tokens"]:
        clusters = links.get(item["token"], ())
        category = classify(item["token"], clusters)
        types[category] += 1
        occurrences[category] += item["count"]
        rows.append(
            {
                **item,
                "category": category,
                "candidate_clusters": list(clusters),
                "logical_hint": item["token"] in LOGICAL or item["token"] in LOGICAL_AMBIGUOUS,
            }
        )
    return {
        **source,
        "version": VERSION,
        "review_sha256": review,
        "audit_sha256": audit,
        "surface_version": source["version"],
        "category_types": dict(sorted(types.items())),
        "category_occurrences": dict(sorted(occurrences.items())),
        "tokens": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    for name in ("content", "review", "audit"):
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = lexical_profile(
            args.content, args.content_sha256, args.review_sha256, args.audit_sha256
        )
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Lexical profile failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private lexical candidates: {result['type_count']} types, no ranking.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
