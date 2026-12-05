"""Build a private affix curriculum authoring inventory, not a teaching rank."""

import argparse
import json
import os
import sys
from pathlib import Path

from english_exam.m4_context_bank import _index, _load, _span

VERSION = "affix-curriculum-inventory-v1"


def inventory(profile, bank, profile_pin, bank_pin):
    if (
        profile["version"] != "affix-candidates-v1"
        or bank["version"] != "context-lesson-bank-v1"
        or bank["status"] != "ASSISTANT_PROVISIONAL"
        or bank["affix_profile_sha256"] != profile_pin
        or bank["snapshot_sha256"] != profile["snapshot_sha256"]
    ):
        raise ValueError("Incompatible curriculum inputs")
    patterns = _index(profile["patterns"], ("id",))
    lessons = _index(bank["lessons"], ("artifact_sha256", "unit_id"))
    if (
        not patterns
        or not lessons
        or len(patterns) != profile["pattern_count"]
        or len(lessons) != bank["lesson_count"]
        or len(lessons) > bank["eligible_units"]
    ):
        raise ValueError("Invalid input counts")
    members = {}
    groups = {key: [] for key in patterns}
    seen_forms = set()
    for key, pattern in patterns.items():
        by_form = _index(pattern["members"], ("form",))
        forms = {form for (form,) in by_form}
        if not forms or seen_forms & forms:
            raise ValueError("Empty or overlapping affix forms")
        seen_forms.update(forms)
        members[key] = by_form
        if (
            pattern["position"] not in ("prefix", "suffix")
            or pattern["distinct_bases"] != len({row["base"] for row in by_form.values()})
            or pattern["year_range"] != len(pattern["year_counts"])
            or pattern["surface_count"] != sum(row["surface_count"] for row in by_form.values())
            or pattern["surface_count"] != sum(pattern["year_counts"].values())
        ):
            raise ValueError("Inconsistent selected affix support")
    if len(seen_forms) != profile["covered_surface_types"]:
        raise ValueError("Inconsistent surface type count")
    total_occurrences = sum(row["surface_count"] for row in patterns.values())
    if total_occurrences != profile["covered_surface_occurrences"]:
        raise ValueError("Inconsistent surface occurrence count")

    unresolved = []
    for key, row in sorted(lessons.items()):
        if row["origin"] != "AUTHORED_PROVISIONAL":
            raise ValueError("Unexpected lesson provenance")
        for stage in ("study", "practice"):
            if _span(row[stage], row["target"]) != row[f"{stage}_span"]:
                raise ValueError("Lesson span mismatch")
        identity = {
            "artifact_sha256": key[0],
            "unit_id": key[1],
            "target": row["target"],
        }
        step = row["morphology"]
        if row["morphology_status"] == "unresolved" and step is None:
            if row["affix_pattern"] is not None:
                raise ValueError("Unexpected unresolved affix link")
            unresolved.append(identity)
            continue
        if row["morphology_status"] != "reviewed_step" or step is None:
            raise ValueError("Invalid lesson morphology status")
        pattern_key = (row["affix_pattern"],)
        pattern = patterns.get(pattern_key)
        member = members.get(pattern_key, {}).get((row["target"],))
        if pattern is None or member is None:
            raise ValueError("Unknown affix lesson member")
        fields = ("id", "position", "affix", "meaning_en", "meaning_fa")
        expected = {**{name: pattern[name] for name in fields}, **member}
        if step != expected:
            raise ValueError("Affix step revision mismatch")
        groups[pattern_key].append(
            {
                **identity,
                "base": member["base"],
                "study": row["study"],
                "practice": row["practice"],
                "status": "NEEDS_AUTHORED_PROBE_AND_REVIEW",
            }
        )
    linked = sum(len(rows) for rows in groups.values())
    if linked != bank["morphology_count"]:
        raise ValueError("Inconsistent affix lesson count")
    ordered = sorted(
        patterns,
        key=lambda key: (
            -patterns[key]["year_range"],
            -patterns[key]["distinct_bases"],
            -patterns[key]["surface_count"],
            key,
        ),
    )
    return {
        "version": VERSION,
        "status": "AUTHORING_ONLY",
        "profile_sha256": profile_pin,
        "bank_sha256": bank_pin,
        "snapshot_sha256": bank["snapshot_sha256"],
        "ordering": "selected_year_range_then_distinct_bases_then_occurrences_then_id",
        "eligible_units": bank["eligible_units"],
        "units_without_context_lesson": bank["eligible_units"] - len(lessons),
        "linked_units": linked,
        "unresolved_units": unresolved,
        "patterns": [
            {
                **patterns[key],
                "lesson_units": groups[key],
                "status": (
                    "NEEDS_AUTHORED_PROBE_AND_REVIEW" if groups[key] else "NO_LINKED_CONTEXT_LESSON"
                ),
            }
            for key in ordered
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("profile", "bank"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        profile = _load(args.profile, args.profile_sha256)
        bank = _load(args.bank, args.bank_sha256)
        result = inventory(profile, bank, args.profile_sha256, args.bank_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Affix inventory failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(f"Private affix authoring inventory: {len(result['patterns'])} patterns.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
