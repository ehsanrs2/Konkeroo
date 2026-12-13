"""Private one-hop derivation evidence and bounded morphology review samples."""

import argparse
import hashlib
import json
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_context_forms import OEWN_PIN, checkpointed, digest
from english_exam.m4_oewn_exam_surface import EXAM_PIN, LEXICAL_PIN, NONKID_PIN

VERSION = "oewn-derivation-evidence-v1"
COVERAGE_PIN = "85423068f9de4ba5ef0bd01346b33c9ff777819842067d3cd6ec7e0fd8aff0c8"
AFFIX_PIN = "df3dcc26e7180c094e70ff5bfcee431e20482c4622544a37d17619f8d8115f02"
SUPPORTED = {"DIRECT", "OEWN_FORM"}
GROUP_COUNTS = {
    "NONKID_SURFACE_MATCH": 2108,
    "NONKID_BASE_OEWN_FORM_CANDIDATE": 62,
    "NONKID_BASE_REGULAR_HYPOTHESIS": 731,
    "OEWN_CANDIDATES_NO_NONKID_FORM_LINK": 1393,
    "NO_OEWN_OR_NONKID_CANDIDATES": 414,
}


def affix_members(profile: dict) -> dict:
    """Attach existing provisional exact members, never guess from substrings."""
    result = {}
    for pattern in profile["patterns"]:
        affix = pattern["affix"]
        position = pattern["position"]
        for member in pattern["members"]:
            form = member["form"]
            base = member["base"]
            written = member["written_base"]
            if position not in {"prefix", "suffix"}:
                raise ValueError("Invalid affix position")
            reconstructed = affix + written if position == "prefix" else written + affix
            if form != reconstructed or form == base or form in result:
                raise ValueError("Invalid or duplicate affix member")
            split = len(affix) if position == "prefix" else len(written)
            result[form] = {
                **member,
                "pattern_id": pattern["id"],
                "affix": affix,
                "position": position,
                "meaning_en": pattern["meaning_en"],
                "meaning_fa": pattern["meaning_fa"],
                "affix_span": [0, split] if position == "prefix" else [split, len(form)],
                "status": "EXISTING_ASSISTANT_PROVISIONAL_PROFILE_MEMBER",
            }
    return result


def derivations(con: sqlite3.Connection, seeds: set[str]) -> tuple[list[dict], dict]:
    """Keep actual directed Sense edges incident on seeds, not transitive closure."""
    edges = []
    incident = defaultdict(list)
    for source, target, ordinal, sl, sp, tl, tp in con.execute(
        """
        SELECT r.source_sense_id, r.target_sense_id, r.ordinal,
               se.lemma, se.normalized_pos, te.lemma, te.normalized_pos
        FROM sense_relation r
        JOIN sense s ON s.sense_id=r.source_sense_id
        JOIN sense t ON t.sense_id=r.target_sense_id
        JOIN lexical_entry se ON se.entry_id=s.entry_id
        JOIN lexical_entry te ON te.entry_id=t.entry_id
        WHERE r.relation='derivation'
        ORDER BY r.source_sense_id, r.ordinal
        """
    ):
        if source not in seeds and target not in seeds:
            continue
        index = len(edges)
        edges.append(
            {
                "source_sense_id": source,
                "target_sense_id": target,
                "ordinal": ordinal,
                "source_lemma": sl,
                "source_pos": sp,
                "target_lemma": tl,
                "target_pos": tp,
                "relation": "derivation",
            }
        )
        for endpoint in (source, target):
            if endpoint in seeds:
                incident[endpoint].append(index)
    return edges, dict(incident)


def sample_rows(rows: list[dict], limit: int = 3) -> list[dict]:
    """Frequency extremes and deterministic hash selection, not accuracy estimates."""
    groups = defaultdict(list)
    for row in rows:
        groups[row["status"]].append(row)
    result = []

    def word(row):
        return row["exam_surface_features"]["token"]

    for _, group in sorted(groups.items()):
        top = sorted(group, key=lambda row: (-row["exam_surface_features"]["count"], word(row)))[
            :limit
        ]
        used = {word(row) for row in top}
        remainder = [row for row in group if word(row) not in used]
        hashed = sorted(
            remainder,
            key=lambda row: hashlib.sha256(
                ("konkeroo-derivation-r1:" + word(row)).encode()
            ).hexdigest(),
        )[:limit]
        for kind, selection in (("HIGH_FREQUENCY", top), ("HASH_SAMPLE", hashed)):
            result.extend({"selection": kind, "row": row} for row in selection)
    selected = {word(item["row"]) for item in result}
    for position in ("prefix", "suffix"):
        remaining = [
            row
            for row in rows
            if row.get("affix_member")
            and row["affix_member"]["position"] == position
            and word(row) not in selected
        ]
        for row in sorted(
            remaining, key=lambda row: (-row["exam_surface_features"]["count"], word(row))
        )[:limit]:
            result.append({"selection": "AFFIX_" + position.upper(), "row": row})
            selected.add(word(row))
    return result


def build(con: sqlite3.Connection, coverage: dict, profile: dict) -> dict:
    members = affix_members(profile)
    rows = []
    seeds = set()
    seen = set()
    observed = {row["exam_surface_features"]["token"] for row in coverage["rows"]}
    counts = Counter()
    for row in coverage["rows"]:
        feature = row["exam_surface_features"]
        word = feature["token"]
        if word in seen or row["selected_sense_id"] is not None:
            raise ValueError("Duplicate or reviewed coverage row")
        seen.add(word)
        supported = {
            sense
            for entry in row["entries"]
            if any(item["kind"] in SUPPORTED for item in entry["evidence"])
            for sense in entry["sense_ids"]
        }
        seeds.update(supported)
        member = members.get(word)
        if member is not None and (
            member["surface_count"] != feature["count"]
            or member["base_observed"] != (member["base"] in observed)
        ):
            raise ValueError("Affix member corpus mismatch")
        rows.append(
            {
                **row,
                "source_supported_sense_ids": sorted(supported),
                "affix_member": member,
                "morphology_status": "UNREVIEWED",
            }
        )
        counts["surface_types"] += 1
        counts["surface_occurrences"] += feature["count"]
        counts["types_with_source_supported_senses"] += bool(supported)
        counts["types_with_affix_profile_member"] += member is not None
    if not set(members) <= seen:
        raise ValueError("Affix profile member missing from corpus")
    edges, incident = derivations(con, seeds)
    for row in rows:
        edge_indices = sorted(
            {
                index
                for sense in row["source_supported_sense_ids"]
                for index in incident.get(sense, [])
            }
        )
        row["derivation_edge_indices"] = edge_indices
        counts["types_with_derivation_edges"] += bool(edge_indices)
        counts["types_with_both_evidence_kinds"] += bool(edge_indices) and (
            row["affix_member"] is not None
        )
    counts["unique_seed_senses"] = len(seeds)
    counts["unique_directed_derivation_edges"] = len(edges)
    counts["seed_senses_with_edges"] = len(incident)
    sample = []
    for item in sample_rows(rows):
        row = item["row"]
        indices = row["derivation_edge_indices"]
        sample.append(
            {
                **item,
                "derivation_edges_preview": [edges[i] for i in indices[:8]],
                "derivation_edge_count": len(indices),
            }
        )
    pins = {"coverage": COVERAGE_PIN, "oewn": OEWN_PIN, "affix_profile": AFFIX_PIN}
    return {
        "version": VERSION,
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "rights_status": "UNVERIFIED",
        "source_sha256s": pins,
        "counts": dict(sorted(counts.items())),
        "rows": rows,
        "derivation_edges": edges,
        "review_sample": {
            "version": "oewn-derivation-review-sample-v1",
            "source_sha256s": pins,
            "status": "UNREVIEWED_PRIVATE_CANDIDATES",
            "rights_status": "UNVERIFIED",
            "rows": sample,
        },
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("coverage", "oewn", "affix-profile", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        db = args.oewn.resolve(strict=True)
        checkpointed(db)
        inputs = [(args.coverage, COVERAGE_PIN), (db, OEWN_PIN), (args.affix_profile, AFFIX_PIN)]
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input digest mismatch")
        coverage = json.loads(args.coverage.read_bytes())
        profile = json.loads(args.affix_profile.read_bytes())
        if (
            coverage["version"] != "oewn-exam-surface-coverage-v1"
            or coverage["source_sha256s"]
            != {"lexical": LEXICAL_PIN, "nonkid": NONKID_PIN, "oewn": OEWN_PIN}
            or Counter(row["status"] for row in coverage["rows"]) != GROUP_COUNTS
            or profile["version"] != "affix-candidates-v1"
            or profile["snapshot_sha256"] != EXAM_PIN
            or profile["profile_sha256"] != LEXICAL_PIN
            or len(profile["patterns"]) != 17
        ):
            raise ValueError("Input contract mismatch")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)) as con:
            con.execute("PRAGMA query_only=ON")
            result = build(con, coverage, profile)
        checkpointed(db)
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input changed during lookup")
        expected = {
            "surface_types": 4708,
            "surface_occurrences": 24724,
            "types_with_affix_profile_member": 70,
        }
        if any(result["counts"][field] != count for field, count in expected.items()):
            raise ValueError("Pinned corpus or affix count mismatch")
        write_private(args.output, result)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Derivation evidence failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(json.dumps(result["counts"], sort_keys=True))
    print("OEWN_DERIVATION_EVIDENCE_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
