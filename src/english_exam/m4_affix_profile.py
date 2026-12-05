"""Private reviewed affix-pattern support, not automatic morphological parsing."""

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

from english_exam.m4_lexical_identity import _load

VERSION = "affix-candidates-v1"


def _word(value):
    return isinstance(value, str) and value.isascii() and value.isalpha() and value.islower()


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _counts(row, field):
    values = row[field]
    if not isinstance(values, dict) or any(type(n) is not int or n <= 0 for n in values.values()):
        raise ValueError("Invalid surface distribution")
    if sum(values.values()) != row["count"]:
        raise ValueError("Inconsistent surface counts")
    return values


def affix_profile(source: dict, review: dict, source_pin: str, review_pin: str) -> dict:
    if source.get("version") != "lexical-candidates-v1":
        raise ValueError("Unsupported lexical profile")
    if (
        set(review) != {"version", "profile_sha256", "status", "patterns"}
        or review["version"] != "affix-review-v1"
        or review["profile_sha256"] != source_pin
        or review["status"] != "ASSISTANT_PROVISIONAL"
    ):
        raise ValueError("Invalid affix review")
    rows = {row["token"]: row for row in source["tokens"]}
    if len(rows) != len(source["tokens"]) or len(rows) != source["type_count"]:
        raise ValueError("Duplicate or missing surface type")
    ids = set()
    seen = set()
    patterns = []
    for pattern in review["patterns"]:
        if set(pattern) != {"id", "position", "affix", "meaning_en", "meaning_fa", "members"}:
            raise ValueError("Invalid pattern fields")
        ident, position, affix = pattern["id"], pattern["position"], pattern["affix"]
        if (
            not _text(ident)
            or ident in ids
            or position not in ("prefix", "suffix")
            or not _word(affix)
            or not _text(pattern["meaning_en"])
            or not _text(pattern["meaning_fa"])
        ):
            raise ValueError("Invalid or duplicate pattern")
        ids.add(ident)
        members = []
        bases = set()
        years = Counter()
        roles = Counter()
        for member in pattern["members"]:
            if set(member) != {"form", "base", "written_base", "review_note"}:
                raise ValueError("Invalid member fields")
            form, base, written = member["form"], member["base"], member["written_base"]
            if not all(_word(word) for word in (form, base, written)):
                raise ValueError("Invalid surface or base spelling")
            reconstructed = affix + written if position == "prefix" else written + affix
            if (
                form != reconstructed
                or form == base
                or form not in rows
                or form in seen
                or not _text(member["review_note"])
            ):
                raise ValueError("Invalid or overlapping reviewed form")
            seen.add(form)
            bases.add(base)
            row = rows[form]
            if type(row["count"]) is not int or row["count"] <= 0:
                raise ValueError("Invalid surface count")
            years.update(_counts(row, "year_counts"))
            roles.update(_counts(row, "role_counts"))
            members.append(
                {**member, "surface_count": row["count"], "base_observed": base in rows}
            )
        if not members:
            raise ValueError("Empty pattern")
        patterns.append(
            {
                **pattern,
                "members": sorted(members, key=lambda member: member["form"]),
                "distinct_bases": len(bases),
                "observed_bases": sum(base in rows for base in bases),
                "surface_count": sum(years.values()),
                "year_counts": dict(sorted(years.items())),
                "role_counts": dict(sorted(roles.items())),
                "year_range": len(years),
            }
        )
    if not patterns:
        raise ValueError("Expected reviewed patterns")
    return {
        "version": VERSION,
        "profile_sha256": source_pin,
        "review_sha256": review_pin,
        "snapshot_sha256": source["snapshot_sha256"],
        "pattern_count": len(patterns),
        "covered_surface_types": len(seen),
        "covered_surface_occurrences": sum(rows[word]["count"] for word in seen),
        "patterns": sorted(patterns, key=lambda pattern: pattern["id"]),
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
        result = affix_profile(source, review, args.profile_sha256, args.review_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Affix profile failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(f"Reviewed affix candidates: {result['pattern_count']} patterns; no ranking.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
