"""Private reviewed thematic candidates with exact passage-level support."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path

from english_exam.m4_corpus_profile import profile, tokens
from english_exam.m4_lexical_identity import _load
from english_exam.m4_phrase_profile import phrases

VERSION = "thematic-candidates-v1"


def thematic_profile(content: Path, pin: str, review: dict, review_pin: str) -> dict:
    source = profile(content, pin)
    if (
        set(review) != {"version", "snapshot_sha256", "status", "themes"}
        or review["version"] != "thematic-review-v1"
        or review["snapshot_sha256"] != pin
        or review["status"] != "ASSISTANT_PROVISIONAL"
        or not isinstance(review["themes"], list)
        or not review["themes"]
    ):
        raise ValueError("Invalid thematic review")
    blob = content.read_bytes()
    if hashlib.sha256(blob).hexdigest() != pin:
        raise ValueError("Content digest mismatch")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(blob)
        con.execute("PRAGMA query_only=ON")
        passages = {
            (year, passage): (kind, Counter(tokens(body)) + Counter(phrases(body)))
            for year, passage, kind, body in con.execute(
                "SELECT year, passage_id, kind, body FROM exam_passage"
            )
        }
    finally:
        con.close()
    if len(passages) != source["passages"]:
        raise ValueError("Passage count mismatch")
    seen_ids = set()
    all_passages = set()
    all_members = set()
    themes = []
    for theme in review["themes"]:
        if set(theme) != {"id", "label", "review_note", "passages", "members"}:
            raise ValueError("Invalid theme fields")
        for field in ("id", "label", "review_note"):
            if not isinstance(theme[field], str) or not theme[field].strip():
                raise ValueError("Expected reviewed theme description")
        if theme["id"] in seen_ids:
            raise ValueError("Duplicate theme identity")
        seen_ids.add(theme["id"])
        selected = set()
        for ref in theme["passages"]:
            if set(ref) != {"year", "passage_id"}:
                raise ValueError("Invalid passage reference")
            key = (ref["year"], ref["passage_id"])
            if key not in passages or key in selected or passages[key][0] != "reading":
                raise ValueError("Invalid or duplicate reading passage")
            selected.add(key)
        if len(selected) < 2:
            raise ValueError("Expected two distinct reading passages")
        all_passages.update(selected)
        support = {}
        members = []
        for word in theme["members"]:
            if (
                not isinstance(word, str)
                or not 1 <= len(tokens(word)) <= 4
                or " ".join(tokens(word)) != word
                or word in support
            ):
                raise ValueError("Invalid or duplicate surface expression")
            hits = {key: passages[key][1][word] for key in selected if passages[key][1][word]}
            if len(hits) < 2:
                raise ValueError("Insufficient passage support")
            support[word] = set(hits)
            all_members.add(word)
            members.append(
                {
                    "expression": word,
                    "count": sum(hits.values()),
                    "passage_range": len(hits),
                    "year_range": len({year for year, _ in hits}),
                    "evidence": [
                        {"year": year, "passage_id": passage, "count": count}
                        for (year, passage), count in sorted(hits.items())
                    ],
                }
            )
        if len(members) < 2:
            raise ValueError("Expected two distinct theme members")
        edges = []
        for left, right in combinations(sorted(support), 2):
            shared = support[left] & support[right]
            if shared:
                edges.append({"left": left, "right": right, "shared_passages": len(shared)})
        themes.append(
            {
                **theme,
                "passages": sorted(
                    theme["passages"], key=lambda ref: (ref["year"], ref["passage_id"])
                ),
                "members": sorted(members, key=lambda member: member["expression"]),
                "edges": edges,
            }
        )
    return {
        "version": VERSION,
        "snapshot_sha256": pin,
        "review_sha256": review_pin,
        "theme_count": len(themes),
        "distinct_passages": len(all_passages),
        "distinct_expressions": len(all_members),
        "memberships": sum(len(theme["members"]) for theme in themes),
        "edge_count": sum(len(theme["edges"]) for theme in themes),
        "themes": sorted(themes, key=lambda theme: theme["id"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        review = _load(args.review, args.review_sha256)
        result = thematic_profile(args.content, args.content_sha256, review, args.review_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(f"Thematic profile failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private thematic candidates: {result['theme_count']} themes; no ranking.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
