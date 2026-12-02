"""Describe reviewed verb forms and related lexemes without merging identities."""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

from english_exam.m4_lexical_identity import _load

VERSION = "word-family-candidates-v1"
INFLECTIONS = frozenset({"regular_inflection", "irregular_inflection"})
RELATIONS = INFLECTIONS | {"derivational_candidate"}


def family_profile(source: dict, review: dict, source_pin: str, review_pin: str) -> dict:
    if source.get("version") != "lexical-candidates-v1":
        raise ValueError("Unsupported lexical profile")
    if (
        set(review) != {"version", "profile_sha256", "status", "families"}
        or review["version"] != "verb-family-review-v1"
        or review["profile_sha256"] != source_pin
        or review["status"] != "ASSISTANT_PROVISIONAL"
    ):
        raise ValueError("Invalid family review")
    rows = {item["token"]: item for item in source["tokens"]}
    if len(rows) != len(source["tokens"]) or len(rows) != source["type_count"]:
        raise ValueError("Duplicate or missing surface type")
    seen = set()
    groups = []
    relations = Counter()

    def claim(word):
        if not isinstance(word, str):
            raise TypeError("Expected surface form")
        if word not in rows or word in seen:
            raise ValueError("Missing or overlapping surface form")
        seen.add(word)
        row = rows[word]
        count = row["count"]
        if type(count) is not int or count <= 0:
            raise ValueError("Invalid count")
        for field in ("role_counts", "year_counts"):
            values = row[field].values()
            if any(type(n) is not int or n <= 0 for n in values) or sum(values) != count:
                raise ValueError("Inconsistent counts")
        return row

    for family in review["families"]:
        if set(family) != {"base", "review_note", "members"}:
            raise ValueError("Invalid family fields")
        if not isinstance(family["review_note"], str) or not family["review_note"].strip():
            raise ValueError("Expected review note")
        base = claim(family["base"])
        role_counts = Counter(base["role_counts"])
        year_counts = Counter(base["year_counts"])
        members = []
        for member in family["members"]:
            if set(member) != {"form", "relation"} or member["relation"] not in RELATIONS:
                raise ValueError("Invalid member relation")
            row = claim(member["form"])
            relation = member["relation"]
            relations[relation] += 1
            if relation in INFLECTIONS:
                role_counts.update(row["role_counts"])
                year_counts.update(row["year_counts"])
            members.append({**member, "surface_count": row["count"]})
        if not members:
            raise ValueError("Empty family")
        groups.append(
            {
                "base": family["base"],
                "review_note": family["review_note"],
                "members": sorted(members, key=lambda member: member["form"]),
                "inflection_surface_count": sum(role_counts.values()),
                "inflection_role_counts": dict(sorted(role_counts.items())),
                "inflection_year_counts": dict(sorted(year_counts.items())),
                "inflection_year_range": len(year_counts),
            }
        )
    if not groups:
        raise ValueError("Expected reviewed families")
    return {
        "version": VERSION,
        "profile_sha256": source_pin,
        "review_sha256": review_pin,
        "snapshot_sha256": source["snapshot_sha256"],
        "family_count": len(groups),
        "relation_counts": dict(sorted(relations.items())),
        "covered_surface_types": len(seen),
        "covered_surface_occurrences": sum(rows[word]["count"] for word in seen),
        "families": sorted(groups, key=lambda group: group["base"]),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("profile", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        source = _load(args.profile, args.profile_sha256)
        review = _load(args.review, args.review_sha256)
        result = family_profile(source, review, args.profile_sha256, args.review_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(
            f"Word family profile failed ({type(exc).__name__}); check private inputs.\n"
        )
        return 1
    print(f"Reviewed family candidates: {result['family_count']}; no identity merge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
