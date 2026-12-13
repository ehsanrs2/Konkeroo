"""Descriptive OEWN and Nonkid coverage of pinned exam surface types."""

import argparse
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_context_forms import OEWN_PIN, TOKEN, Lookup, checkpointed, digest

LEXICAL_PIN = "7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50"
NONKID_PIN = "cc4e563b590d6c2faaf5e6f70299f32e6fa8b63eee143197faf69b8a3b2a9de3"
EXAM_PIN = "5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a"


def surface_key(word: str) -> str:
    """Match the earlier exam/Nonkid surface evidence normalization."""
    return word.lower().replace("’", "'")


def ranks_by_word(nonkid: dict) -> dict:
    ranks = defaultdict(list)
    for row in nonkid["rows"]:
        normalized = surface_key(row["word"])
        if TOKEN.fullmatch(normalized):
            ranks[normalized].append(row["rank"])
    return dict(ranks)


def build(lookup: Lookup, lexical: dict, nonkid: dict) -> dict:
    """Keep all surface rows and independent evidence, without merging frequencies."""
    ranks = ranks_by_word(nonkid)
    rows = []
    counts = Counter()
    band_counts = defaultdict(Counter)
    seen = set()
    for feature in lexical["tokens"]:
        word = feature["token"]
        if word in seen:
            raise ValueError("Duplicate exam surface")
        seen.add(word)
        surface_ranks = ranks.get(surface_key(word), [])
        candidates = []
        form_ranks = set()
        hypothesis_ranks = set()
        kinds = set()
        for entry in lookup.candidates(word):
            evidence = entry["evidence"]
            entry_kinds = {item["kind"] for item in evidence}
            kinds.update(entry_kinds)
            base_ranks = ranks.get(surface_key(entry["lemma"]), [])
            if surface_key(entry["lemma"]) != surface_key(word):
                if "OEWN_FORM" in entry_kinds:
                    form_ranks.update(base_ranks)
                if "REGULAR_HYPOTHESIS" in entry_kinds:
                    hypothesis_ranks.update(base_ranks)
            candidates.append(
                {
                    "entry_id": entry["entry_id"],
                    "lemma": entry["lemma"],
                    "source_pos": entry["source_pos"],
                    "normalized_pos": entry["normalized_pos"],
                    "evidence": evidence,
                    "nonkid_headword_ranks": base_ranks,
                    "sense_ids": [sense["sense_id"] for sense in entry["senses"]],
                }
            )
        if surface_ranks:
            status = "NONKID_SURFACE_MATCH"
        elif form_ranks:
            status = "NONKID_BASE_OEWN_FORM_CANDIDATE"
        elif hypothesis_ranks:
            status = "NONKID_BASE_REGULAR_HYPOTHESIS"
        elif candidates:
            status = "OEWN_CANDIDATES_NO_NONKID_FORM_LINK"
        else:
            status = "NO_OEWN_OR_NONKID_CANDIDATES"
        counts["types"] += 1
        counts["occurrences"] += feature["count"]
        for kind in sorted(kinds):
            counts[kind + "_types"] += 1
        counts["multiple_entry_candidate_types"] += len(candidates) > 1
        counts["outside_nonkid_types"] += not surface_ranks
        counts["outside_nonkid_occurrences"] += feature["count"] if not surface_ranks else 0
        band_counts[status]["types"] += 1
        band_counts[status]["occurrences"] += feature["count"]
        rows.append(
            {
                "exam_surface_features": feature,
                "status": status,
                "nonkid_surface_ranks": surface_ranks,
                "nonkid_form_base_ranks": sorted(form_ranks),
                "nonkid_hypothesis_base_ranks": sorted(hypothesis_ranks),
                "entries": candidates,
                "selected_entry_id": None,
                "selected_sense_id": None,
            }
        )
    return {
        "version": "oewn-exam-surface-coverage-v1",
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "rights_status": "UNVERIFIED",
        "source_sha256s": {"lexical": LEXICAL_PIN, "nonkid": NONKID_PIN, "oewn": OEWN_PIN},
        "counts": dict(sorted(counts.items())),
        "exclusive_status_counts": {
            status: dict(counter) for status, counter in sorted(band_counts.items())
        },
        "rows": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("lexical", "nonkid", "oewn", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        db = args.oewn.resolve(strict=True)
        checkpointed(db)
        inputs = [(args.lexical, LEXICAL_PIN), (args.nonkid, NONKID_PIN), (db, OEWN_PIN)]
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input digest mismatch")
        lexical = json.loads(args.lexical.read_bytes())
        nonkid = json.loads(args.nonkid.read_bytes())
        if (
            lexical["version"] != "lexical-candidates-v1"
            or lexical["snapshot_sha256"] != EXAM_PIN
            or nonkid["version"] != "nonkid-private-candidates-v1"
            or nonkid["rights_status"] != "UNVERIFIED"
            or len(nonkid["rows"]) != 5000
        ):
            raise ValueError("Input contract mismatch")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)) as con:
            con.execute("PRAGMA query_only=ON")
            result = build(Lookup(con), lexical, nonkid)
        checkpointed(db)
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input changed during lookup")
        expected = {
            "types": 4708,
            "occurrences": 24724,
            "outside_nonkid_types": 2600,
            "outside_nonkid_occurrences": 12535,
        }
        if any(result["counts"][field] != count for field, count in expected.items()):
            raise ValueError("Pinned exam coverage count mismatch")
        write_private(args.output, result)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Surface coverage failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(json.dumps({k: result[k] for k in ("counts", "exclusive_status_counts")}, sort_keys=True))
    print("OEWN_EXAM_SURFACE_COVERAGE_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
