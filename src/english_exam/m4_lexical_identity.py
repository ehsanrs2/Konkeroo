"""Profile explicitly reviewed inflection candidates without merging lexical identities."""

import argparse
import hashlib
import json
import os
import sys
from collections import Counter
from pathlib import Path

VERSION = "lexical-identity-v1"


def _object(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise ValueError("Duplicate JSON key")
        value[key] = item
    return value


def _load(path: Path, pin: str) -> dict:
    blob = path.read_bytes()
    if hashlib.sha256(blob).hexdigest() != pin:
        raise ValueError("File digest mismatch")
    value = json.loads(blob, object_pairs_hook=_object)
    if not isinstance(value, dict):
        raise TypeError("Expected object")
    return value


def identity_profile(source: dict, review: dict, source_pin: str, review_pin: str) -> dict:
    if source.get("version") != "lexical-candidates-v1":
        raise ValueError("Unsupported lexical profile")
    if (
        set(review) != {"version", "profile_sha256", "status", "pairs"}
        or review["version"] != "noun-inflection-review-v1"
        or review["profile_sha256"] != source_pin
        or review["status"] != "ASSISTANT_PROVISIONAL"
    ):
        raise ValueError("Invalid review policy or pin")
    rows = {item["token"]: item for item in source["tokens"]}
    if len(rows) != len(source["tokens"]) or len(rows) != source["type_count"]:
        raise ValueError("Duplicate or missing surface type")
    seen = set()
    groups = []
    for pair in review["pairs"]:
        if set(pair) != {"base", "plural", "review_note"}:
            raise ValueError("Invalid review fields")
        base, plural = pair["base"], pair["plural"]
        if not isinstance(base, str) or not isinstance(plural, str):
            raise TypeError("Expected surface forms")
        if (
            not isinstance(pair["review_note"], str)
            or not pair["review_note"].strip()
            or base == plural
            or base in seen
            or plural in seen
            or base not in rows
            or plural not in rows
            or not base.isascii()
            or not base.isalpha()
            or base != base.lower()
            or plural
            not in (base + "s", base + "es", base[:-1] + "ies" if base.endswith("y") else "")
        ):
            raise ValueError("Invalid or overlapping reviewed pair")
        seen.update((base, plural))
        role_counts = Counter(rows[base]["role_counts"]) + Counter(rows[plural]["role_counts"])
        year_counts = Counter(rows[base]["year_counts"]) + Counter(rows[plural]["year_counts"])
        count = rows[base]["count"] + rows[plural]["count"]
        if sum(role_counts.values()) != count or sum(year_counts.values()) != count:
            raise ValueError("Inconsistent surface counts")
        groups.append(
            {
                **pair,
                "relation": "noun_plural_candidate",
                "surface_count": count,
                "role_counts": dict(sorted(role_counts.items())),
                "year_counts": dict(sorted(year_counts.items())),
                "year_range": len(year_counts),
            }
        )
    if not groups:
        raise ValueError("Expected reviewed pairs")
    return {
        "version": VERSION,
        "profile_sha256": source_pin,
        "review_sha256": review_pin,
        "snapshot_sha256": source["snapshot_sha256"],
        "group_count": len(groups),
        "covered_surface_types": len(seen),
        "covered_surface_occurrences": sum(group["surface_count"] for group in groups),
        "groups": sorted(groups, key=lambda group: group["base"]),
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
        result = identity_profile(source, review, args.profile_sha256, args.review_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Lexical identity failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Reviewed inflection candidates: {result['group_count']} pairs; no identity merge.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
