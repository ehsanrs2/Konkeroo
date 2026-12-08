"""Attach explicit reviewed affix steps to private supplemental senses."""

import argparse
import os
import sys
from pathlib import Path

from english_exam.m4_context_bank import _index, _load
from english_exam.m4_unit_lexical_profile import _json_bytes

VERSION = "supplemental-morphology-sidecar-v1"
POS = {"Noun", "Verb", "Adjective", "Adverb"}
REVIEW_FIELDS = {
    "version",
    "status",
    "catalog_sha256",
    "affix_profile_sha256",
    "entries",
}
REVIEWED_FIELDS = {
    "sense_id",
    "status",
    "pattern_id",
    "base_pos",
    "derived_pos",
    "base_meaning_fa",
    "review_note",
}
UNRESOLVED_FIELDS = {"sense_id", "status", "reason"}
UNRESOLVED_REASONS = {
    "NOT_REVIEWED",
    "NOT_IN_REVIEWED_PROFILE",
    "AMBIGUOUS_ANALYSIS",
}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _profile(value, snapshot):
    if (
        value.get("version") != "affix-candidates-v1"
        or not _text(value.get("profile_sha256"))
        or value.get("snapshot_sha256") != snapshot
        or type(value.get("pattern_count")) is not int
        or not isinstance(value.get("patterns"), list)
        or len(value["patterns"]) != value["pattern_count"]
    ):
        raise ValueError("Incompatible pinned affix profile")
    patterns = _index(value["patterns"], ("id",))
    if not patterns:
        raise ValueError("Empty affix profile")
    for pattern in patterns.values():
        if (
            pattern["position"] not in ("prefix", "suffix")
            or not _text(pattern["affix"])
            or not _text(pattern["meaning_en"])
            or not _text(pattern["meaning_fa"])
        ):
            raise ValueError("Invalid reviewed affix pattern")
        members = _index(pattern["members"], ("form",))
        if not members:
            raise ValueError("Empty reviewed affix pattern")
        for form, member in members.items():
            if (
                not _text(form[0])
                or not _text(member["base"])
                or not _text(member["written_base"])
                or not _text(member["review_note"])
            ):
                raise ValueError("Invalid reviewed affix member")
            reconstructed = (
                pattern["affix"] + member["written_base"]
                if pattern["position"] == "prefix"
                else member["written_base"] + pattern["affix"]
            )
            if reconstructed != form[0] or member["base"] == form[0]:
                raise ValueError("Affix member reconstruction mismatch")
    return patterns


def _step(sense, entry, patterns):
    pattern = patterns.get((entry["pattern_id"],))
    if pattern is None:
        raise ValueError("Unknown reviewed affix pattern")
    if entry["derived_pos"] != sense["pos"] or entry["base_pos"] not in POS:
        raise ValueError("Morphology POS mismatch")
    if not _text(entry["base_meaning_fa"]) or not _text(entry["review_note"]):
        raise ValueError("Missing base meaning or morphology review note")
    member = _index(pattern["members"], ("form",)).get((sense["headword"],))
    if member is None:
        raise ValueError("Headword is not a member of the reviewed affix pattern")
    form = sense["headword"]
    affix = pattern["affix"]
    written_base = member["written_base"]
    if pattern["position"] == "prefix":
        affix_span = [0, len(affix)]
        base_span = [len(affix), len(form)]
    else:
        base_span = [0, len(written_base)]
        affix_span = [len(written_base), len(form)]
    return {
        "status": "reviewed_step",
        "pattern_id": pattern["id"],
        "position": pattern["position"],
        "affix": affix,
        "affix_meaning_en": pattern["meaning_en"],
        "affix_meaning_fa": pattern["meaning_fa"],
        "base": member["base"],
        "written_base": written_base,
        "base_pos": entry["base_pos"],
        "derived_pos": entry["derived_pos"],
        "base_meaning_fa": entry["base_meaning_fa"],
        "affix_span": affix_span,
        "written_base_span": base_span,
        "base_observed": member["base_observed"],
        "surface_count": member["surface_count"],
        "profile_review_note": member["review_note"],
        "sense_review_note": entry["review_note"],
    }


def sidecar(catalog_path, catalog_pin, profile_path, profile_pin, review_path, review_pin):
    """Return a provisional morphology sidecar; never infer from substrings."""
    catalog = _load(catalog_path, catalog_pin)
    profile = _load(profile_path, profile_pin)
    review = _load(review_path, review_pin)
    if (
        catalog.get("version") != "supplemental-sense-catalog-v1"
        or catalog.get("status") != "ASSISTANT_PROVISIONAL"
        or catalog.get("scope") != "PRIVATE_AUTHORING_ONLY"
        or type(catalog.get("sense_count")) is not int
        or not isinstance(catalog.get("senses"), list)
        or len(catalog["senses"]) != catalog["sense_count"]
        or not catalog["senses"]
    ):
        raise ValueError("Invalid supplemental sense catalog")
    if (
        set(review) != REVIEW_FIELDS
        or review["version"] != "supplemental-morphology-review-v1"
        or review["status"] != "ASSISTANT_PROVISIONAL"
        or review["catalog_sha256"] != catalog_pin
        or review["affix_profile_sha256"] != profile_pin
        or not isinstance(review["entries"], list)
    ):
        raise ValueError("Incompatible morphology review")
    patterns = _profile(profile, catalog["snapshot_sha256"])
    if any(
        not _text(sense.get("sense_id"))
        or not _text(sense.get("headword"))
        or sense.get("pos") not in POS
        for sense in catalog["senses"]
    ):
        raise ValueError("Invalid catalog sense identity")
    senses = _index(catalog["senses"], ("sense_id",))
    entries = _index(review["entries"], ("sense_id",))
    if len(senses) != catalog["sense_count"] or set(senses) != set(entries):
        raise ValueError("Morphology review must cover every catalog sense exactly once")
    annotated = []
    for sense_id, sense in sorted(senses.items()):
        entry = entries[sense_id]
        if entry["status"] == "reviewed_step":
            if set(entry) != REVIEWED_FIELDS:
                raise ValueError("Invalid reviewed morphology fields")
            morphology = _step(sense, entry, patterns)
        elif entry["status"] == "unresolved":
            if (
                set(entry) != UNRESOLVED_FIELDS
                or entry["reason"] not in UNRESOLVED_REASONS
            ):
                raise ValueError("Invalid unresolved morphology record")
            morphology = {"status": "unresolved", "reason": entry["reason"]}
        else:
            raise ValueError("Unknown morphology review status")
        annotated.append({"sense_id": sense_id[0], "morphology": morphology})
    reviewed_count = sum(row["morphology"]["status"] == "reviewed_step" for row in annotated)
    return {
        "version": VERSION,
        "status": "ASSISTANT_PROVISIONAL",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "snapshot_sha256": catalog["snapshot_sha256"],
        "catalog_sha256": catalog_pin,
        "affix_profile_sha256": profile_pin,
        "review_sha256": review_pin,
        "sense_count": len(annotated),
        "reviewed_step_count": reviewed_count,
        "unresolved_count": len(annotated) - reviewed_count,
        "senses": annotated,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "affix-profile", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = sidecar(
            args.catalog,
            args.catalog_sha256,
            args.affix_profile,
            args.affix_profile_sha256,
            args.review,
            args.review_sha256,
        )
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(_json_bytes(result))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Supplemental morphology failed ({type(exc).__name__}); check inputs.\\n")
        return 1
    print(
        f"Private morphology sidecar: {result['reviewed_step_count']} reviewed steps; "
        f"{result['unresolved_count']} unresolved; no learning units created."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
