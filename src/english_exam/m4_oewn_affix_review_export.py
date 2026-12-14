"""Export all remaining pinned affix hypotheses in one private run."""

import argparse
import json
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_context_forms import OEWN_PIN, checkpointed, digest
from english_exam.m4_oewn_context_routing import (
    DERIVATION_PIN,
    VERSION,
    contexts,
    sense_definitions,
)
from english_exam.m4_oewn_derivation import AFFIX_PIN
from english_exam.m4_oewn_exam_surface import EXAM_PIN

PARENT_PIN = "f2e079213d307d204986d1c7e8fb42ff1729da4a7da6d7c05449fab7076ccb71"
PACKETS_PIN = "99b2cb2e3056398b7a176e4a9e972cae3fa21565081c8ee3bac43e17b46ef3ac"
SOURCE_PINS = {
    "derivation": DERIVATION_PIN,
    "affix_profile": AFFIX_PIN,
    "exam": EXAM_PIN,
    "oewn": OEWN_PIN,
}
BATCH_SIZE = 24


def identity(candidate: dict) -> tuple:
    return tuple(
        candidate[k] for k in ("form", "base", "pattern_id", "base_pos", "derived_pos")
    )


def remaining(parent: dict, first: dict) -> list[dict]:
    """Exclude the exact diagnostic proposals, not all forms sharing a spelling."""
    candidates = parent["affix_candidates"]
    by_id = {identity(c): c for c in candidates}
    if len(by_id) != len(candidates):
        raise ValueError("Duplicate candidate identity")
    prior = first["review_packets"]
    if prior != parent["review_packets"]:
        raise ValueError("Diagnostic packet mismatch")
    used = set()
    for packet in prior:
        ident = identity(packet)
        if ident in used or ident not in by_id:
            raise ValueError("Invalid diagnostic identity")
        if any(packet.get(k) != v for k, v in by_id[ident].items()):
            raise ValueError("Diagnostic candidate mismatch")
        used.add(ident)
    return sorted(
        (c for ident, c in by_id.items() if ident not in used),
        key=lambda c: (-c["surface_count"], identity(c)),
    )


def build(parent: dict, first: dict, exam: sqlite3.Connection, oewn: sqlite3.Connection) -> dict:
    candidates = remaining(parent, first)
    words = {c["form"] for c in candidates} | {c["base"] for c in candidates if c["base_observed"]}
    examples = contexts(exam, words)
    packets = []
    for c in candidates:
        definitions = sense_definitions(oewn, c)
        if not definitions or any(not values for values in definitions.values()):
            raise ValueError("Missing source Sense definition")
        if not examples.get(c["form"]):
            raise ValueError("Missing derived form context")
        if c["base_observed"] and not examples.get(c["base"]):
            raise ValueError("Missing observed base context")
        packets.append(
            {
                **c,
                "form_contexts": examples[c["form"]],
                "base_contexts": examples.get(c["base"], []),
                "sense_definitions": definitions,
            }
        )
    return {
        "version": "oewn-affix-remaining-review-packets-v1",
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "rights_status": "UNVERIFIED",
        "parent_sha256": PARENT_PIN,
        "diagnostic_packets_sha256": PACKETS_PIN,
        "source_sha256s": SOURCE_PINS,
        "counts": {
            "proposals": len(packets),
            "distinct_forms": len({p["form"] for p in packets}),
            "diagnostic_proposals_excluded": len(first["review_packets"]),
            "batches": (len(packets) + BATCH_SIZE - 1) // BATCH_SIZE,
        },
        "batches": [
            {"batch": i // BATCH_SIZE + 1, "review_packets": packets[i : i + BATCH_SIZE]}
            for i in range(0, len(packets), BATCH_SIZE)
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("parent", "diagnostic", "exam", "oewn", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        exam = args.exam.resolve(strict=True)
        oewn = args.oewn.resolve(strict=True)
        inputs = [
            (args.parent, PARENT_PIN),
            (args.diagnostic, PACKETS_PIN),
            (exam, EXAM_PIN),
            (oewn, OEWN_PIN),
        ]
        for db in (exam, oewn):
            checkpointed(db)
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input digest mismatch")
        parent = json.loads(args.parent.read_bytes())
        first = json.loads(args.diagnostic.read_bytes())
        if (
            parent["version"] != VERSION
            or first["version"] != "oewn-context-routing-affix-review-packets-v1"
            or first["parent_sha256"] != PARENT_PIN
            or parent["source_sha256s"] != SOURCE_PINS
            or first["source_sha256s"] != SOURCE_PINS
            or first["counts"] != parent["counts"]
            or len(parent["affix_candidates"]) != 195
            or len(first["review_packets"]) != 13
        ):
            raise ValueError("Pinned packet contract mismatch")
        with (
            closing(sqlite3.connect(exam.as_uri() + "?mode=ro&immutable=1", uri=True)) as ec,
            closing(sqlite3.connect(oewn.as_uri() + "?mode=ro&immutable=1", uri=True)) as oc,
        ):
            ec.execute("PRAGMA query_only=ON")
            oc.execute("PRAGMA query_only=ON")
            result = build(parent, first, ec, oc)
        for db in (exam, oewn):
            checkpointed(db)
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input changed during export")
        if result["counts"]["proposals"] != 182:
            raise ValueError("Unexpected remaining proposal count")
        write_private(args.output, result)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Affix review export failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(json.dumps(result["counts"], sort_keys=True))
    print("OEWN_AFFIX_REMAINING_REVIEW_PACKETS_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
