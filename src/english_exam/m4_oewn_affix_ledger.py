"""Validate the pinned private affix review ledger; never approve content."""

import argparse
import hashlib
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

FILES = {
    "ledger": (
        "oewn-affix-review-ledger-r1.json",
        "3591eb56ca9d04ca0aac62dcaee6ca77092637d98211afd5a9a56c79611de1b1",
    ),
    "diagnostic_packets": (
        "oewn-context-routing-affix-review-packets-r1.json",
        "99b2cb2e3056398b7a176e4a9e972cae3fa21565081c8ee3bac43e17b46ef3ac",
    ),
    "remaining_packets": (
        "oewn-affix-remaining-review-packets-r1.json",
        "0e2bbbb4c81125b7241bf92c8e1ca6b6316795deada8960dc621009e76d93fd9",
    ),
    "diagnostic": (
        "oewn-affix-context-review-r1-provisional.json",
        "1b837c65b5ee80e3dcbf6b720a472b806b2b1f0c68e9403579f0c91e4fce9558",
    ),
    "remaining": (
        "oewn-affix-remaining-review-r1-provisional.json",
        "64ee76a696dcca4f66acc069aefa016a64a18e7617859d11eff614043173ab12",
    ),
}
IDENTITY = ("form", "base", "pattern_id", "base_pos", "derived_pos")
TOKEN = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")
PROVISIONAL = "ASSISTANT_PROVISIONAL_NOT_CATALOG"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def identity(row):
    return tuple(row[k] for k in IDENTITY)


def sentence(text, target, *, phrase=False):
    words = [m.group().lower() for m in TOKEN.finditer(text)]
    if phrase:
        matches = re.findall(r"(?<![A-Za-z])" + re.escape(target) + r"(?![A-Za-z])", text.lower())
        count = len(matches)
    else:
        count = words.count(target)
    require(len(words) >= 4 and count == 1, "Sentence target contract")
    require(text.strip().endswith((".", "?", "!")), "Sentence punctuation")


def check_lesson(lesson, packet):
    require(tuple(lesson["identity"]) == identity(packet), "Lesson identity")
    require(lesson["headword"] == packet["form"], "Lesson headword")
    require(lesson["selected_sense_id"] is None, "Selected Sense prohibited")
    require(lesson["status"] == "AUTHORED_PROVISIONAL_NOT_CATALOG", "Lesson status")
    sense = lesson["proposed_oewn_sense_id"]
    require(sense is None or sense in packet["derived_direct_sense_ids"], "Unknown Sense")
    if lesson["pos"] != packet["derived_pos"]:
        require(
            lesson["headword"] == "unlike" and lesson["pos"] == "preposition" and sense is None,
            "Lesson POS mismatch",
        )
    for key in ("meaning_fa", "study_fa", "practice_fa"):
        require(bool(lesson[key].strip()), "Missing Persian text")
    for key in ("study_en", "practice_en"):
        sentence(lesson[key], lesson["headword"])
    require(
        lesson["study_en"].strip().lower() != lesson["practice_en"].strip().lower(),
        "Repeated sentence",
    )


def check_contexts(packet, record, source):
    if source == "diagnostic":
        require(record["base_context_count"] == len(packet["base_contexts"]), "Base contexts")
        refs = record["form_context_reviews"]
        require(len(refs) == len(packet["form_contexts"]), "Form contexts")
        for index, (ref, ctx) in enumerate(zip(refs, packet["form_contexts"], strict=True)):
            require(ref["context_index"] == index, "Context index")
            require(
                all(ref["source_ref"][k] == ctx[k] for k in ref["source_ref"]),
                "Context reference",
            )
            require(
                ref["document_sha256"] == ctx["document_sha256"]
                and ref["target_offset_in_excerpt"] == ctx["target_offset_in_excerpt"],
                "Context provenance",
            )
            sense = ref["proposed_sense_id"]
            require(sense is None or sense in packet["derived_direct_sense_ids"], "Context Sense")
    else:
        require(record["base_observed"] == packet["base_observed"], "Base observed")
        require(
            record["source_edge_indices"]
            == sorted({e["edge_index"] for e in packet["sense_edge_evidence"]}),
            "Edge indices",
        )
        for role in ("form", "base"):
            refs = [
                {
                    **{k: v for k, v in ctx.items() if k != "excerpt"},
                    "excerpt_sha256": hashlib.sha256(ctx["excerpt"].encode()).hexdigest(),
                }
                for ctx in packet[role + "_contexts"]
            ]
            require(record[role + "_context_refs"] == refs, "Context reference mismatch")


def validate(bundle):
    ledger = bundle["ledger"]
    require(ledger["version"] == "oewn-affix-review-ledger-r1", "Ledger version")
    for key, data in bundle.items():
        expected = "UNREVIEWED_PRIVATE_CANDIDATES" if key.endswith("_packets") else PROVISIONAL
        require(data["status"] == expected and data["rights_status"] == "UNVERIFIED", "Status gate")
        require(data["parent_sha256"] == ledger["parent_sha256"], "Parent mismatch")
        require(data["source_sha256s"] == ledger["source_sha256s"], "Source mismatch")
    require(
        ledger["source_artifact_sha256s"]
        == {name: pin for key, (name, pin) in FILES.items() if key != "ledger"},
        "Artifact pins",
    )
    packets = {
        "diagnostic": bundle["diagnostic_packets"]["review_packets"],
        "remaining": [
            p for b in bundle["remaining_packets"]["batches"] for p in b["review_packets"]
        ],
    }
    by_id = {}
    expected_reviews = {}
    originals = {}
    for source, rows in packets.items():
        review = bundle[source]
        require(review["packet_sha256"] == FILES[source + "_packets"][1], "Review packet pin")
        require(len(rows) == len(review["reviews"]), "Review count")
        for index, (packet, record) in enumerate(zip(rows, review["reviews"], strict=True), 1):
            ident = identity(packet)
            require(
                ident not in by_id and identity(record) == ident, "Duplicate or mismatched identity"
            )
            require(
                packet["selected_sense_id"] is None and record["selected_sense_id"] is None,
                "Selected Sense prohibited",
            )
            for field in (
                "affix",
                "affix_span",
                "written_base",
                "position",
                "surface_count",
                "evidence_kind",
            ):
                require(record[field] == packet[field], "Review source field mismatch")
            check_contexts(packet, record, source)
            by_id[ident] = (source, packet)
            expected_reviews[ident] = (source, index, record)
        for item in review["lessons" if source == "diagnostic" else "lesson_drafts"]:
            require(item["lesson_id"] not in originals, "Duplicate original lesson")
            originals[item["lesson_id"]] = (source, item)
    seen = set()
    for row in ledger["reviews"]:
        ident = tuple(row["identity"])
        require(ident in expected_reviews and ident not in seen, "Ledger review identity")
        seen.add(ident)
        source, index, original = expected_reviews[ident]
        require(
            (row["review_source"], row["review_index"], row["review"]) == (source, index, original),
            "Ledger review mismatch",
        )
        require(row["review_artifact"] == FILES[source][0], "Review artifact mismatch")
        require(
            row["selected_sense_id"] is None and row["status"] == "PROVISIONAL_REVIEW_NOT_ACCEPTED",
            "Review acceptance prohibited",
        )
    require(seen == set(by_id), "Missing ledger reviews")
    lesson_ids = set()
    for lesson in ledger["lesson_drafts"]:
        lid = lesson["lesson_id"]
        require(lid in originals and lid not in lesson_ids, "Lesson identity coverage")
        lesson_ids.add(lid)
        source, original = originals[lid]
        require(
            lesson["original_lesson"] == original and lesson["review_source"] == source,
            "Original lesson mismatch",
        )
        owner, packet = by_id[tuple(lesson["identity"])]
        require(owner == source, "Lesson review source")
        check_lesson(lesson, packet)
        aliases = (
            {
                "study_en": "study",
                "practice_en": "practice",
                "proposed_oewn_sense_id": "proposed_sense_id",
            }
            if source == "diagnostic"
            else {}
        )
        for field in (
            "headword",
            "pos",
            "meaning_fa",
            "study_en",
            "practice_en",
            "study_fa",
            "practice_fa",
            "proposed_oewn_sense_id",
        ):
            require(
                lesson[field] == original[aliases.get(field, field)], "Lesson projection mismatch"
            )
        if source == "diagnostic":
            require(original["base"] == packet["base"], "Lesson base mismatch")
        if source == "remaining":
            require(
                expected_reviews[identity(packet)][1] == original["proposal_index"],
                "Lesson proposal index",
            )
            supported = any(
                e["derived_sense_id"] == lesson["proposed_oewn_sense_id"]
                for e in packet["sense_edge_evidence"]
            )
            require(
                supported == original["source_edge_supports_proposed_derived_sense"],
                "Edge support mismatch",
            )
    require(lesson_ids == set(originals), "Missing lessons")
    transfers = ledger["remaining_transfer_exercises"]
    require(transfers == bundle["remaining"]["transfer_exercises"], "Transfer mismatch")
    for exercise in transfers:
        index = exercise["source_proposal_index"]
        require(1 <= index <= len(packets["remaining"]), "Transfer proposal index")
        require(
            exercise["source_pattern_id"] == packets["remaining"][index - 1]["pattern_id"],
            "Transfer pattern",
        )
        sentence(exercise["sentence_en"], exercise["new_target"])
    diagnostic_lessons = bundle["diagnostic"]["lessons"]
    for lesson in diagnostic_lessons:
        sentence(
            lesson["transfer"]["sentence"],
            lesson["transfer"]["target"],
            phrase=lesson["headword"] == "unlike",
        )
    forms = defaultdict(list)
    for ident in by_id:
        forms[ident[0]].append(list(ident))
    competing = {word: sorted(ids) for word, ids in forms.items() if len(ids) > 1}
    require(competing == ledger["competing_forms"], "Competing analyses mismatch")
    counts = {
        "proposals": len(by_id),
        "distinct_forms": len(forms),
        "competing_forms": len(competing),
        "lesson_drafts": len(lesson_ids),
        "lesson_drafts_with_proposed_oewn_id": sum(
            lesson["proposed_oewn_sense_id"] is not None for lesson in ledger["lesson_drafts"]
        ),
        "transfer_exercises": len(transfers) + len(diagnostic_lessons),
    }
    require(counts == ledger["counts"], "Ledger counts mismatch")
    return {
        **counts,
        "review_status": PROVISIONAL,
        "rights_status": "UNVERIFIED",
        "accepted_senses": 0,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", required=True, type=Path)
    args = parser.parse_args(argv)
    try:
        bundle = {}
        for key, (name, pin) in FILES.items():
            raw = (args.directory / name).read_bytes()
            require(hashlib.sha256(raw).hexdigest() == pin, "Input digest mismatch")
            bundle[key] = json.loads(raw)
        print(json.dumps(validate(bundle), sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(f"Ledger validation failed ({type(exc).__name__}): {exc}\n")
        return 1
    print("OEWN_AFFIX_REVIEW_LEDGER_R1_VALIDATED_NOT_APPROVED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
