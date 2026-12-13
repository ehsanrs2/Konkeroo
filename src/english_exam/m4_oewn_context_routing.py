"""Private contextual review routing and bounded affix hypotheses, not a curriculum."""

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

from english_exam.m4_corpus_profile import TOKEN
from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_context_forms import OEWN_PIN, checkpointed, digest
from english_exam.m4_oewn_derivation import AFFIX_PIN, COVERAGE_PIN, GROUP_COUNTS, affix_members
from english_exam.m4_oewn_exam_surface import EXAM_PIN, LEXICAL_PIN

DERIVATION_PIN = "57b57082b87e68f9462e1bdbdc7e00136f42ca4003f16480efeaf360d5942f1e"
VERSION = "oewn-context-routing-affix-candidates-v1"
# Policy hypotheses only. These POS pairs restrict proposals, not accepted meanings.
PATTERN_POS = {
    "able-capacity": {("verb", "adjective")},
    "al-related": {("noun", "adjective")},
    "ation-process": {("verb", "noun")},
    "dis-negative": {("verb", "verb"), ("adjective", "adjective")},
    "ful-with": {("noun", "adjective")},
    "ify-make": {("noun", "verb"), ("adjective", "verb")},
    "im-negative": {("adjective", "adjective")},
    "in-negative": {("adjective", "adjective")},
    "ion-process": {("verb", "noun")},
    "ir-negative": {("adjective", "adjective")},
    "ism-practice": {("noun", "noun"), ("adjective", "noun")},
    "ity-state": {("adjective", "noun")},
    "ive-property": {("verb", "adjective")},
    "less-without": {("noun", "adjective")},
    "ment-result": {("verb", "noun")},
    "tion-process": {("verb", "noun")},
    "un-negative": {("adjective", "adjective")},
    "ize-proposal": {("noun", "verb"), ("adjective", "verb")},
}
EXTRA_PATTERNS = [
    {
        "id": "ize-proposal",
        "affix": "ize",
        "position": "suffix",
        "meaning_en": "form a verb associated with the base",
        "meaning_fa": "فعل‌ساز؛ عمل مرتبط با پایه",
    }
]
WORD = re.compile(r"[a-z]+")


def flags_and_route(row: dict) -> dict:
    """Review queues may overlap; never convert a surface hint into contextual POS."""
    feature = row["exam_surface_features"]
    category = feature["category"]
    flags = set()
    routes = set()
    if category == "function_candidate":
        routes.add("GRAMMAR_REVIEW")
    if category == "logical_candidate" or feature["logical_hint"]:
        routes.add("LOGIC_REVIEW")
    if category == "ambiguous":
        flags.add("EXISTING_AMBIGUITY_HINT")
        routes.add("CONTEXT_REVIEW")
    if category == "content_candidate":
        routes.add("CONTENT_REVIEW")
    if category == "unclassified":
        routes.add("UNCLASSIFIED_REVIEW")
    if not row["entries"]:
        flags.add("NO_LEXICAL_CANDIDATES")
        routes.add("SOURCE_GAP_REVIEW")
    if len(row["entries"]) > 1:
        flags.add("MULTIPLE_ENTRIES")
        routes.add("CONTEXT_REVIEW")
    for entry in row["entries"]:
        evidence = entry["evidence"]
        kinds = {item["kind"] for item in evidence}
        if any(item.get("exact_spelling") is False for item in evidence):
            flags.add("CASEFOLD_COLLISION_POSSIBLE")
            routes.add("CONTEXT_REVIEW")
        if "OEWN_FORM" in kinds:
            routes.add("INFLECTION_REVIEW")
        if "REGULAR_HYPOTHESIS" in kinds:
            routes.add("INFLECTION_REVIEW")
            if any(
                item["kind"] == "REGULAR_HYPOTHESIS" and item["base"] != entry["lemma"]
                for item in evidence
            ):
                flags.add("REGULAR_BASE_SPELLING_MISMATCH")
            if not kinds & {"DIRECT", "OEWN_FORM"}:
                flags.add("HYPOTHESIS_ONLY_ENTRY")
                routes.add("CONTEXT_REVIEW")
    if "'" in feature["token"]:
        flags.add("APOSTROPHE_REVIEW")
        routes.add("ORTHOGRAPHY_REVIEW")
    if "-" in feature["token"]:
        flags.add("HYPHEN_REVIEW")
        routes.add("ORTHOGRAPHY_REVIEW")
    if row["affix_member"] is not None or row["derivation_edge_indices"]:
        routes.add("MORPHOLOGY_REVIEW")
    return {"routes": sorted(routes), "flags": sorted(flags), "selected_sense_id": None}


def exact_entries(row: dict) -> list[dict]:
    return [
        entry
        for entry in row["entries"]
        if entry["lemma"] == row["exam_surface_features"]["token"]
        and any(item["kind"] == "DIRECT" and item["exact_spelling"] for item in entry["evidence"])
    ]


def written_base(form: str, base: str, affix: str, position: str) -> str | None:
    """Only explicit concatenation or bounded suffix spelling changes."""
    if not WORD.fullmatch(form) or not WORD.fullmatch(base) or base == form:
        return None
    if position == "prefix":
        return base if affix + base == form else None
    candidates = [base]
    if base.endswith("e"):
        candidates.append(base[:-1])
    if base.endswith("y") and len(base) > 2 and base[-2] not in "aeiou":
        candidates.append(base[:-1] + "i")
    for written in candidates:
        if written + affix == form:
            return written
    return None


def affix_candidates(derivation: dict, profile: dict) -> list[dict]:
    """One-step proposed analyses, with distinct spelling and actual Sense-edge evidence."""
    rows = {r["exam_surface_features"]["token"]: r for r in derivation["rows"]}
    members = affix_members(profile)
    patterns = [*profile["patterns"], *EXTRA_PATTERNS]
    edges = derivation["derivation_edges"]
    direct = {word: exact_entries(row) for word, row in rows.items()}
    result = []
    for form, row in sorted(rows.items()):
        if form in members or not direct[form]:
            continue
        direct_senses = {sense for entry in direct[form] for sense in entry["sense_ids"]}
        pairs = defaultdict(list)
        for index in row["derivation_edge_indices"]:
            edge = edges[index]
            for first, second in (("source", "target"), ("target", "source")):
                if (
                    edge[first + "_lemma"] == form
                    and edge[first + "_sense_id"] in direct_senses
                ):
                    pair = (edge[second + "_lemma"], edge[second + "_pos"], edge[first + "_pos"])
                    pairs[pair].append(
                        {
                            "edge_index": index,
                            "base_sense_id": edge[second + "_sense_id"],
                            "derived_sense_id": edge[first + "_sense_id"],
                        }
                    )
        for pattern in patterns:
            ident, affix, position = pattern["id"], pattern["affix"], pattern["position"]
            allowed = PATTERN_POS[ident]
            possible = set(pairs)
            # Negative prefixes need not have derivation edges. Keep this weaker
            # evidence only when both spellings have exact observed entries.
            if position == "prefix" and form.startswith(affix):
                base = form[len(affix) :]
                possible.update(
                    (base, b["normalized_pos"], d["normalized_pos"])
                    for b in direct.get(base, [])
                    for d in direct[form]
                )
            for base, bp, dp in sorted(possible):
                if (bp, dp) not in allowed:
                    continue
                written = written_base(form, base, affix, position)
                if written is None:
                    continue
                links = pairs.get((base, bp, dp), [])
                if not links and position != "prefix":
                    continue
                split = len(affix) if position == "prefix" else len(written)
                result.append(
                    {
                        "pattern_id": ident,
                        "position": position,
                        "affix": affix,
                        "form": form,
                        "base": base,
                        "written_base": written,
                        "base_pos": bp,
                        "derived_pos": dp,
                        "affix_span": [0, split] if position == "prefix" else [split, len(form)],
                        "base_observed": base in rows,
                        "surface_count": row["exam_surface_features"]["count"],
                        "evidence_kind": "OEWN_SENSE_EDGE" if links else "OBSERVED_SPELLING_POS",
                        "sense_edge_evidence": links,
                        "base_direct_sense_ids": sorted(
                            {
                                sense
                                for entry in direct.get(base, [])
                                if entry["normalized_pos"] == bp
                                for sense in entry["sense_ids"]
                            }
                        ),
                        "derived_direct_sense_ids": sorted(
                            {
                                sense
                                for entry in direct[form]
                                if entry["normalized_pos"] == dp
                                for sense in entry["sense_ids"]
                            }
                        ),
                        "selected_sense_id": None,
                        "status": "UNREVIEWED_AFFIX_HYPOTHESIS",
                    }
                )
    return result


def select_candidates(candidates: list[dict]) -> list[dict]:
    """At most one high-count example per pattern/evidence tier plus explicit proposals."""
    groups = defaultdict(list)
    for candidate in candidates:
        groups[(candidate["pattern_id"], candidate["evidence_kind"])].append(candidate)
    chosen = []
    for _, items in sorted(groups.items()):
        chosen.append(min(items, key=lambda x: (-x["surface_count"], x["form"], x["base"])))
    for candidate in candidates:
        if (candidate["form"], candidate["base"]) in {
            ("criticize", "critic"),
            ("disruptive", "disrupt"),
        } and candidate not in chosen:
            chosen.append(candidate)
    return chosen


def contexts(con: sqlite3.Connection, words: set[str]) -> dict:
    """Bounded authentic excerpts; retain original spelling and source offsets."""
    result = defaultdict(list)
    queries = [
        (
            "stem",
            (
                "SELECT year, question_number, section, stem FROM exam_question "
                "WHERE stem IS NOT NULL AND content_review_status='OWNER_CONFIRMED_TRANSCRIPTION' "
                "ORDER BY year DESC, question_number"
            ),
        ),
        (
            "option",
            (
                "SELECT o.year, o.question_number, q.section, o.body, o.position "
                "FROM exam_option o JOIN exam_question q USING (year, question_number) "
                "WHERE q.content_review_status='OWNER_CONFIRMED_TRANSCRIPTION' "
                "ORDER BY o.year DESC, o.question_number, o.position"
            ),
        ),
        (
            "passage",
            "SELECT year, passage_id, kind, body FROM exam_passage ORDER BY year DESC, passage_id",
        ),
    ]
    for role, query in queries:
        found = Counter()
        for year, source_id, section, body, *extra in con.execute(query):
            normalized = body.replace("’", "'")
            for match in TOKEN.finditer(normalized):
                word = match.group().lower()
                if word not in words or found[word] >= 2:
                    continue
                start = max(0, match.start() - 150)
                end = min(len(body), match.end() + 150)
                result[word].append(
                    {
                        "year": year,
                        "source_id": source_id,
                        "section": section,
                        "role": role,
                        "option_position": extra[0] if extra else None,
                        "document_sha256": hashlib.sha256(body.encode()).hexdigest(),
                        "excerpt": body[start:end],
                        "target_offset_in_excerpt": match.start() - start,
                        "target_surface": body[match.start() : match.end()],
                    }
                )
                found[word] += 1
    return dict(result)


def sense_definitions(con: sqlite3.Connection, candidate: dict) -> dict:
    senses = {
        link[field]
        for link in candidate["sense_edge_evidence"]
        for field in ("base_sense_id", "derived_sense_id")
    }
    senses.update(candidate["base_direct_sense_ids"])
    senses.update(candidate["derived_direct_sense_ids"])
    result = {}
    for sense in sorted(senses):
        result[sense] = [
            definition
            for (definition,) in con.execute(
                "SELECT d.definition FROM sense s JOIN synset_definition d USING (synset_id) "
                "WHERE s.sense_id=? ORDER BY d.ordinal",
                (sense,),
            )
        ]
    return result


def build(derivation: dict, profile: dict, exam: sqlite3.Connection, oewn: sqlite3.Connection):
    candidates = affix_candidates(derivation, profile)
    candidate_forms = {c["form"] for c in candidates}
    routes = []
    route_counts = Counter()
    flag_counts = Counter()
    for row in derivation["rows"]:
        routing = flags_and_route(row)
        feature = row["exam_surface_features"]
        if feature["token"] in candidate_forms:
            routing["routes"] = sorted(set(routing["routes"]) | {"MORPHOLOGY_REVIEW"})
        routes.append({"token": feature["token"], "count": feature["count"], **routing})
        route_counts.update(routing["routes"])
        flag_counts.update(routing["flags"])
    selected = select_candidates(candidates)
    words = {c["form"] for c in selected} | {c["base"] for c in selected if c["base_observed"]}
    examples = contexts(exam, words)
    packets = [
        {
            **c,
            "form_contexts": examples.get(c["form"], []),
            "base_contexts": examples.get(c["base"], []),
            "sense_definitions": sense_definitions(oewn, c),
        }
        for c in selected
    ]
    return {
        "version": VERSION,
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "rights_status": "UNVERIFIED",
        "source_sha256s": {
            "derivation": DERIVATION_PIN,
            "affix_profile": AFFIX_PIN,
            "exam": EXAM_PIN,
            "oewn": OEWN_PIN,
        },
        "counts": {
            "surface_types": len(routes),
            "surface_occurrences": sum(r["count"] for r in routes),
            "route_memberships": dict(sorted(route_counts.items())),
            "flag_memberships": dict(sorted(flag_counts.items())),
            "affix_hypotheses": len(candidates),
            "affix_candidate_forms": len({c["form"] for c in candidates}),
            "affix_evidence_counts": dict(Counter(c["evidence_kind"] for c in candidates)),
            "review_packets": len(packets),
        },
        "routes": routes,
        "affix_candidates": candidates,
        "review_packets": packets,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("derivation", "affix-profile", "exam", "oewn", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        exam = args.exam.resolve(strict=True)
        oewn = args.oewn.resolve(strict=True)
        inputs = [
            (args.derivation, DERIVATION_PIN),
            (args.affix_profile, AFFIX_PIN),
            (exam, EXAM_PIN),
            (oewn, OEWN_PIN),
        ]
        for db in (exam, oewn):
            checkpointed(db)
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input digest mismatch")
        derivation = json.loads(args.derivation.read_bytes())
        profile = json.loads(args.affix_profile.read_bytes())
        if (
            derivation["version"] != "oewn-derivation-evidence-v1"
            or derivation["source_sha256s"]
            != {"coverage": COVERAGE_PIN, "oewn": OEWN_PIN, "affix_profile": AFFIX_PIN}
            or Counter(r["status"] for r in derivation["rows"]) != GROUP_COUNTS
            or profile["profile_sha256"] != LEXICAL_PIN
            or profile["snapshot_sha256"] != EXAM_PIN
            or len(affix_members(profile)) != 70
        ):
            raise ValueError("Pinned source contract mismatch")
        with (
            closing(sqlite3.connect(exam.as_uri() + "?mode=ro&immutable=1", uri=True)) as ec,
            closing(sqlite3.connect(oewn.as_uri() + "?mode=ro&immutable=1", uri=True)) as oc,
        ):
            ec.execute("PRAGMA query_only=ON")
            oc.execute("PRAGMA query_only=ON")
            result = build(derivation, profile, ec, oc)
        for db in (exam, oewn):
            checkpointed(db)
        if any(digest(path) != pin for path, pin in inputs):
            raise ValueError("Input changed during lookup")
        if (
            result["counts"]["surface_types"] != 4708
            or result["counts"]["surface_occurrences"] != 24724
        ):
            raise ValueError("Unexpected corpus counts")
        write_private(args.output, result)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Context routing failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(json.dumps(result["counts"], sort_keys=True))
    print("OEWN_CONTEXT_ROUTING_AFFIX_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
