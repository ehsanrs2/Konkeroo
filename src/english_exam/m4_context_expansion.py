"""Audit append-only expansion of structurally validated private context banks."""

import argparse
import json
import os
import sys
from pathlib import Path

from english_exam.m4_context_authoring import KEYS, MAX_LIMIT
from english_exam.m4_context_authoring import VERSION as PACKET_VERSION
from english_exam.m4_context_bank import VERSION as BANK_VERSION
from english_exam.m4_context_bank import _index, _load, _span

VERSION = "context-expansion-audit-v1"
MATCH_FIELDS = (
    "cluster_id",
    "prompt_sha256",
    "target",
    "meaning_fa",
    "source_question_id",
    "source_ref",
    "source_span",
)


def _bank_rows(bank):
    if bank["version"] != BANK_VERSION or bank["status"] != "ASSISTANT_PROVISIONAL":
        raise ValueError("Unexpected bank version or status")
    rows = _index(bank["lessons"], KEYS)
    if (
        not rows
        or len(rows) != bank["lesson_count"]
        or len(rows) > bank["eligible_units"]
        or len({row["target"] for row in rows.values()}) != bank["distinct_targets"]
        or sum(row["morphology"] is not None for row in rows.values()) != bank["morphology_count"]
    ):
        raise ValueError("Inconsistent bank counts")
    for row in rows.values():
        if row["origin"] != "AUTHORED_PROVISIONAL":
            raise ValueError("Unexpected lesson provenance")
        for stage in ("study", "practice"):
            if _span(row[stage], row["target"]) != row[f"{stage}_span"]:
                raise ValueError("Lesson span mismatch")
    return rows


def audit(previous_path, previous_pin, packet_path, packet_pin, expanded_path, expanded_pin):
    """Compare exact pinned outputs; callers must build both banks with the validator."""
    previous = _load(previous_path, previous_pin)
    packet = _load(packet_path, packet_pin)
    expanded = _load(expanded_path, expanded_pin)
    old = _bank_rows(previous)
    new = _bank_rows(expanded)
    shared = ("snapshot_sha256", "unit_profile_sha256", "eligible_units")
    if (
        packet["version"] != PACKET_VERSION
        or packet["status"] != "AUTHORING_ONLY"
        or packet["bank_sha256"] != previous_pin
        or any(previous[field] != expanded[field] for field in (*shared, "affix_profile_sha256"))
        or any(previous[field] != packet[field] for field in shared)
        or previous["review_sha256"] == expanded["review_sha256"]
    ):
        raise ValueError("Incompatible expansion revisions")
    candidates = _index(packet["candidates"], KEYS)
    dispositions = packet["dispositions"]
    limit = packet["limit"]
    if (
        type(limit) is not int
        or not 1 <= limit <= MAX_LIMIT
        or not 1 <= len(candidates) <= limit
        or any(type(count) is not int or count < 0 for count in dispositions.values())
        or sum(dispositions.values()) != previous["eligible_units"]
        or dispositions.get("selected_for_authoring") != len(candidates)
        or dispositions.get("existing_lesson") != len(old)
        or candidates.keys() & old.keys()
    ):
        raise ValueError("Inconsistent packet coverage")
    old_targets = {row["target"] for row in old.values()}
    candidate_targets = {row["target"] for row in candidates.values()}
    if (
        len(candidate_targets) != len(candidates)
        or old_targets & candidate_targets
        or any(row["status"] != "NEEDS_AUTHORING_AND_REVIEW" for row in candidates.values())
    ):
        raise ValueError("Invalid packet target or status")
    if not old.keys() <= new.keys() or any(new[key] != row for key, row in old.items()):
        raise ValueError("Previous lesson removed or changed")
    added = new.keys() - old.keys()
    if not added or not added <= candidates.keys():
        raise ValueError("Expansion must add only packet candidates")
    for key in added:
        if any(new[key][field] != candidates[key][field] for field in MATCH_FIELDS):
            raise ValueError("Added lesson does not match packet metadata")
    return {
        "version": VERSION,
        "status": "APPEND_ONLY_PROVISIONAL",
        "snapshot_sha256": previous["snapshot_sha256"],
        "previous_bank_sha256": previous_pin,
        "packet_sha256": packet_pin,
        "expanded_bank_sha256": expanded_pin,
        "eligible_units": previous["eligible_units"],
        "previous_lessons": len(old),
        "expanded_lessons": len(new),
        "added_lessons": len(added),
        "packet_candidates": len(candidates),
        "packet_candidates_not_added": len(candidates) - len(added),
        "expanded_distinct_targets": expanded["distinct_targets"],
        "expanded_morphology_count": expanded["morphology_count"],
        "eligible_without_lesson": previous["eligible_units"] - len(new),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("previous-bank", "packet", "expanded-bank"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = audit(
            args.previous_bank,
            args.previous_bank_sha256,
            args.packet,
            args.packet_sha256,
            args.expanded_bank,
            args.expanded_bank_sha256,
        )
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Expansion audit failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Added provisional lessons: {result['added_lessons']}; previous lessons unchanged.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
