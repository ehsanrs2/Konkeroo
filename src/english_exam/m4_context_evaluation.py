"""Build and validate blind, stratified context-evidence evaluation packets.

Packets are private review aids. Their labels do not promote lessons or authorize
use in the adaptive scheduler.
"""

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

from english_exam.m4_core_check import SENSE_PIN, STRUCTURAL_PIN, pinned_json

VERSION = "context-evaluation-packet-v1"
SENSE_FIT = {"fits_target", "competing_sense", "uncertain"}
PEDAGOGY = {"suitable", "unsuitable", "uncertain"}
TRANSLATION = {"accurate", "inaccurate", "uncertain", "not_available"}
STRATA = ("both", "sense_only", "structural_only", "neither")


def _id(lesson_id, sentence_id, text):
    raw = json.dumps([lesson_id, sentence_id, text], ensure_ascii=False, separators=(",", ":"))
    return hashlib.sha256(raw.encode()).hexdigest()


def build_packet(sense, structural, ledger, per_stratum=20):
    """Return a deterministic blind packet and a separately stored answer key."""
    if type(per_stratum) is not int or per_stratum < 1:
        raise ValueError("per_stratum must be a positive integer")
    if sense["ledger_sha256"] != structural["ledger_sha256"]:
        raise ValueError("Rankings use different lesson ledgers")
    lessons = {row["lesson_id"]: row for row in ledger["lesson_drafts"]}
    if len(lessons) != len(ledger["lesson_drafts"]):
        raise ValueError("Duplicate lesson IDs")
    # The ranker outputs contain the complete candidate pool, not only selected
    # rows. Map each exact sentence to every lesson explicitly named by source.
    pool = {}
    for report in (sense, structural):
        for candidate in report["candidates"]:
            english = candidate["english"]
            for lesson_id in candidate["candidate_lesson_ids"]:
                lesson = lessons.get(lesson_id)
                if (
                    lesson is None
                    or lesson["headword"].casefold() != candidate["headword"].casefold()
                ):
                    raise ValueError("Candidate lesson/headword link is invalid")
                key = (lesson_id, english["sentence_id"], english["text"])
                pool[key] = candidate

    # The helper returns only non-empty shortlisted strata. Recover exact sets
    # directly from the pinned ranking records so empty and neither are explicit.
    def selected(report):
        result = set()
        text_by_id = {
            (row["headword"], row["english"]["sentence_id"]): row["english"]["text"]
            for row in report["candidates"]
        }
        for ranking in report["lesson_rankings"]:
            for choice in ranking["shortlist"]:
                result.add(
                    (
                        ranking["lesson_id"],
                        choice["sentence_id"],
                        text_by_id[(ranking["headword"], choice["sentence_id"])],
                    )
                )
        return result

    sense_set = selected(sense)
    structural_set = selected(structural)
    grouped = {name: [] for name in STRATA}
    for key in pool:
        in_sense, in_structural = key in sense_set, key in structural_set
        group = (
            "both"
            if in_sense and in_structural
            else "sense_only"
            if in_sense
            else "structural_only"
            if in_structural
            else "neither"
        )
        ident = _id(*key)
        grouped[group].append((ident, key))

    selected_rows, answer_key = [], {}
    for group in STRATA:
        choices = sorted(grouped[group])[:per_stratum]
        for ident, (lesson_id, sentence_id, sentence) in choices:
            candidate = pool[(lesson_id, sentence_id, sentence)]
            english = candidate["english"]
            selected_rows.append(
                {
                    "id": ident,
                    "lesson_id": lesson_id,
                    "headword": lessons[lesson_id]["headword"],
                    "part_of_speech": lessons[lesson_id]["pos"],
                    "target_meaning_fa": lessons[lesson_id]["meaning_fa"],
                    "sentence_id": sentence_id,
                    "sentence": sentence,
                    "target_span": english["headword_span"],
                    "candidate_translation": candidate.get("translation"),
                    "labels": None,
                }
            )
            answer_key[ident] = group

    packet = {
        "version": VERSION,
        "status": "BLIND_REVIEW_REQUIRED",
        "source_pins": {
            "sense": SENSE_PIN,
            "structural": STRUCTURAL_PIN,
            "ledger": sense["ledger_sha256"],
        },
        "sampling": {
            "method": "stable_sha256_order_within_stratum",
            "per_stratum_cap": per_stratum,
            "available": {key: len(value) for key, value in grouped.items()},
            "sampled": {key: sum(answer_key[x] == key for x in answer_key) for key in STRATA},
        },
        "review_policy": "Label each dimension independently. Use not_available when no Persian translation is supplied. Do not infer ranker membership.",
        "rows": sorted(selected_rows, key=lambda row: row["id"]),
    }
    return packet, {"version": VERSION, "rows": answer_key}


def validate_review(packet, review):
    """Validate complete, independent labels without making a promotion decision."""
    if packet.get("version") != VERSION or review.get("version") != VERSION:
        raise ValueError("Unsupported evaluation packet version")
    expected = {row["id"] for row in packet["rows"]}
    rows = review.get("rows")
    if not isinstance(rows, dict) or set(rows) != expected:
        raise ValueError("Review IDs must exactly match the packet")
    for ident, labels in rows.items():
        if not isinstance(labels, dict):
            raise TypeError(f"Invalid labels for {ident}")
        if labels.get("sense_fit") not in SENSE_FIT:
            raise ValueError(f"Invalid sense_fit for {ident}")
        if labels.get("pedagogical_suitability") not in PEDAGOGY:
            raise ValueError(f"Invalid pedagogical_suitability for {ident}")
        if labels.get("translation_quality") not in TRANSLATION:
            raise ValueError(f"Invalid translation_quality for {ident}")
        candidate = next(row for row in packet["rows"] if row["id"] == ident)
        if (
            candidate["candidate_translation"] is None
            and labels["translation_quality"] != "not_available"
        ):
            raise ValueError(f"Translation is unavailable for {ident}")
        if not isinstance(labels.get("reviewer"), str) or not labels["reviewer"].strip():
            raise ValueError(f"Missing reviewer for {ident}")
        if not isinstance(labels.get("rationale"), str) or not labels["rationale"].strip():
            raise ValueError(f"Missing rationale for {ident}")
    return {"status": "LABELS_VALIDATED_NOT_CONTENT_APPROVED", "row_count": len(expected)}


def validate_batches(packet, batches):
    """Check blind batches against one packet without opening the membership key."""
    digest = hashlib.sha256(
        json.dumps(packet, sort_keys=True, ensure_ascii=False).encode()
    ).hexdigest()
    candidates = {row["id"]: row for row in packet["rows"]}
    if packet.get("version") != VERSION or len(candidates) != len(packet["rows"]):
        raise ValueError("Invalid packet")
    seen = set()
    for batch in batches:
        rows = batch["rows"]
        if (
            batch.get("packet_digest") != digest
            or batch.get("scope") != "assistant_provisional"
            or not isinstance(rows, dict)
            or not rows
            or seen.intersection(rows)
            or not rows.keys() <= candidates.keys()
        ):
            raise ValueError("Invalid or overlapping blind batch")
        validate_review({**packet, "rows": [candidates[i] for i in rows]}, batch)
        for ident, labels in rows.items():
            for field in (
                "pos_compatible",
                "natural",
                "useful_context",
                "morphology_relevant",
                "ambiguous",
            ):
                if labels.get(field) not in ("yes", "no", "uncertain"):
                    raise ValueError(f"Missing judgment for {field}")
            if labels.get("confidence") not in ("low", "medium", "high"):
                raise ValueError("Invalid confidence")
            if (
                candidates[ident]["candidate_translation"] is not None
                and labels["translation_quality"] == "not_available"
            ):
                raise ValueError("Translation present")
        seen.update(rows)
    return {
        "status": "ASSISTANT_PROVISIONAL_ONLY",
        "reviewed": len(seen),
        "remaining": len(candidates) - len(seen),
    }


def compare_locked(packet, membership, batches):
    """Describe the blind sample and post-stratify within each shortlist."""
    from collections import Counter

    if validate_batches(packet, batches)["remaining"]:
        raise ValueError("Incomplete review")
    labels = {i: r for b in batches for i, r in b["rows"].items()}
    key = membership["rows"]
    sizes = packet["sampling"]["available"]
    counts = Counter(key.values())
    if (
        membership["version"] != VERSION
        or labels.keys() != key.keys()
        or set(sizes) != set(STRATA)
        or counts != Counter(packet["sampling"]["sampled"])
        or set(counts) - set(STRATA)
        or any(not 0 < counts[g] <= sizes[g] for g in STRATA)
    ):
        raise ValueError("Invalid membership or empty stratum")
    result = {}
    for name, groups in [
        *((g, (g,)) for g in STRATA),
        ("sense", ("both", "sense_only")),
        ("structural", ("both", "structural_only")),
    ]:
        sample = {i: labels[i] for i, g in key.items() if g in groups}
        total = sum(sizes[g] for g in groups)
        stats = {"sample": len(sample), "pool": total}
        for metric, condition in {
            "fit": lambda r: r["sense_fit"] == "fits_target",
            "abstained": lambda r: r["sense_fit"] == "uncertain",
            "usable": lambda r: (
                r["sense_fit"] == "fits_target"
                and r["pedagogical_suitability"] == "suitable"
                and all(r[k] == "yes" for k in ("natural", "pos_compatible", "useful_context"))
                and r["ambiguous"] == "no"
            ),
        }.items():
            hits = Counter(key[i] for i, r in sample.items() if condition(r))
            stats[metric] = {
                "sample_hits": sum(hits.values()),
                "estimated_rate": sum(sizes[g] * hits[g] / counts[g] for g in groups) / total,
            }
        result[name] = stats
    return result


def locked_comparison(directory, packet, membership):
    lock = (directory / "assistant-review-lock-v1.sha256").read_bytes()
    if (
        hashlib.sha256(lock).hexdigest()
        != "7826cd8a93ecc157f63342619a1c8e88a5b7461246da8ac3b0e4c7c4fabf7d9c"
    ):
        raise ValueError("Unknown assistant review revision")
    batches = []
    for line in lock.decode().splitlines():
        digest, name = line.split()
        batches.append(pinned_json(directory / name, digest))
    return {
        "scope": "assistant_provisional_english_only",
        "strata_and_shortlists": compare_locked(packet, membership, batches),
    }


def _write_private(path, data):
    encoded = (json.dumps(data, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(encoded)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--packet", type=Path, help="Create blind packet at this new path")
    mode.add_argument("--validate", nargs=2, metavar=("PACKET", "REVIEW"))
    mode.add_argument(
        "--validate-batches",
        nargs="+",
        metavar="PATH",
        help="Packet followed by provisional batches",
    )
    parser.add_argument("--per-stratum", type=int, default=20)
    args = parser.parse_args(argv)
    try:
        if args.validate_batches:
            packet, *batches = [
                json.loads(Path(path).read_text(encoding="utf-8")) for path in args.validate_batches
            ]
            if not batches:
                raise ValueError("Missing batches")
            print(json.dumps(validate_batches(packet, batches), sort_keys=True))
            return 0
        if args.validate:
            packet = json.loads(Path(args.validate[0]).read_text(encoding="utf-8"))
            review = json.loads(Path(args.validate[1]).read_text(encoding="utf-8"))
            print(json.dumps(validate_review(packet, review), sort_keys=True))
            return 0
        artifacts = args.root / "artifacts"
        sense = pinned_json(artifacts / "tatoeba-sense-evidence-r1.json", SENSE_PIN)
        structural = pinned_json(
            artifacts / "tatoeba-ranked-english-lesson-evidence-r1.json", STRUCTURAL_PIN
        )
        ledger = pinned_json(artifacts / "oewn-affix-review-ledger-r1.json", sense["ledger_sha256"])
        packet, answer_key = build_packet(sense, structural, ledger, args.per_stratum)
        _write_private(args.packet, packet)
        _write_private(args.packet.with_suffix(args.packet.suffix + ".key"), answer_key)
        print(json.dumps(packet["sampling"], sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(
            f"Context evaluation failed ({type(exc).__name__}). Check private inputs.\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
