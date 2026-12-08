"""Validate human decisions for private Tatoeba sentence-pair candidates."""

import argparse
import os
import re
import sys
from pathlib import Path

from english_exam.m4_context_bank import _load, _span
from english_exam.m4_unit_lexical_profile import _json_bytes

VERSION = "tatoeba-reviewed-candidates-v1"
TATOEBA_URL = "https://tatoeba.org/en/sentences/show/"
LICENSES = {
    "CC BY 2.0 FR": {
        "url": "https://creativecommons.org/licenses/by/2.0/fr/",
        "attribution_required": True,
    },
    "CC0 1.0": {
        "url": "https://creativecommons.org/publicdomain/zero/1.0/",
        "attribution_required": False,
    },
}
ARCHIVES = {"sentences_detailed", "links", "sentences_base", "sentences_cc0"}
CANDIDATE_FIELDS = {
    "headword",
    "candidate_sense_ids",
    "english",
    "translation",
    "pair_relation",
    "status",
}
SENTENCE_FIELDS = {
    "sentence_id",
    "text",
    "author",
    "date_modified",
    "url",
    "license",
}
ENGLISH_FIELDS = SENTENCE_FIELDS | {"headword_span"}
LICENSE_FIELDS = {"id", "url", "attribution_required", "author"}
REVIEW_FIELDS = {
    "headword",
    "english_sentence_id",
    "translation_sentence_id",
    "sense_id",
    "decision",
    "semantic_review",
    "translation_review",
    "rights_review",
    "suitability_review",
    "review_note",
}
DECISION_STATES = {"ACCEPT", "REJECT", "HOLD"}
SEMANTIC_STATES = {"MATCHES_SENSE", "MISMATCH", "UNREVIEWED"}
TRANSLATION_STATES = {"ACCURATE", "INACCURATE", "UNREVIEWED"}
RIGHTS_STATES = {"COMPATIBLE", "INCOMPATIBLE", "UNREVIEWED"}
SUITABILITY_STATES = {"SUITABLE", "UNSUITABLE", "UNREVIEWED"}
HEX_SHA256 = re.compile(r"[0-9a-f]{64}")


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _license(sentence):
    license_data = sentence["license"]
    if not isinstance(license_data, dict) or set(license_data) != LICENSE_FIELDS:
        raise ValueError("Invalid sentence license metadata")
    license_id = license_data["id"]
    expected = LICENSES.get(license_id)
    if (
        expected is None
        or license_data["url"] != expected["url"]
        or license_data["attribution_required"] is not expected["attribution_required"]
        or license_data["author"] != sentence["author"]
    ):
        raise ValueError("Inconsistent sentence license metadata")
    if expected["attribution_required"] and not _text(license_data["author"]):
        raise ValueError("Missing required Tatoeba author attribution")
    if license_data["author"] is not None and not isinstance(license_data["author"], str):
        raise ValueError("Invalid Tatoeba author")
    return license_id


def _candidate(row):
    if not isinstance(row, dict) or set(row) != CANDIDATE_FIELDS:
        raise ValueError("Invalid Tatoeba candidate fields")
    word = row["headword"]
    if (
        not isinstance(word, str)
        or not word.islower()
        or not isinstance(row["candidate_sense_ids"], list)
        or not row["candidate_sense_ids"]
        or any(not _text(value) for value in row["candidate_sense_ids"])
        or row["candidate_sense_ids"] != sorted(set(row["candidate_sense_ids"]))
        or row["pair_relation"] != "PERSIAN_SENTENCE_DIRECTLY_TRANSLATED_FROM_ENGLISH"
        or row["status"] != "NEEDS_BILINGUAL_AND_SENSE_REVIEW"
    ):
        raise ValueError("Invalid Tatoeba candidate identity")
    english = row["english"]
    translation = row["translation"]
    if (
        not isinstance(english, dict)
        or set(english) != ENGLISH_FIELDS
        or not isinstance(translation, dict)
        or set(translation) != SENTENCE_FIELDS
    ):
        raise ValueError("Invalid Tatoeba sentence fields")
    for sentence in (english, translation):
        if (
            type(sentence["sentence_id"]) is not int
            or sentence["sentence_id"] <= 0
            or not _text(sentence["text"])
            or not isinstance(sentence["date_modified"], str)
            or sentence["url"] != f"{TATOEBA_URL}{sentence['sentence_id']}"
            or (sentence["author"] is not None and not isinstance(sentence["author"], str))
        ):
            raise ValueError("Invalid Tatoeba sentence identity")
        _license(sentence)
    if english["sentence_id"] == translation["sentence_id"]:
        raise ValueError("English and translation sentence IDs must differ")
    if _span(english["text"], word) != english["headword_span"]:
        raise ValueError("Tatoeba headword span mismatch")
    if (
        english["license"]["id"] == "CC BY 2.0 FR"
        and translation["license"]["id"] == "CC0 1.0"
    ):
        raise ValueError("Incompatible CC BY original and CC0 translation")
    return (word, english["sentence_id"], translation["sentence_id"])


def review(candidates_path, candidates_pin, review_path, review_pin):
    """Create a private reviewed sidecar; acceptance is not runtime adoption."""
    candidates = _load(candidates_path, candidates_pin)
    decisions_doc = _load(review_path, review_pin)
    if (
        not isinstance(candidates, dict)
        or candidates.get("version") != "tatoeba-sentence-candidates-v1"
        or candidates.get("status") != "CANDIDATE_NEEDS_SEMANTIC_REVIEW"
        or candidates.get("scope") != "PRIVATE_AUTHORING_ONLY"
        or not isinstance(candidates.get("source"), dict)
        or not isinstance(candidates.get("language_codes"), dict)
        or not isinstance(candidates.get("candidates"), list)
        or type(candidates.get("candidate_count")) is not int
        or len(candidates["candidates"]) != candidates["candidate_count"]
    ):
        raise ValueError("Invalid Tatoeba candidate packet")
    source = candidates["source"]
    archive_pins = source.get("archive_sha256")
    languages = candidates["language_codes"]
    if (
        set(source) != {"source_id", "release", "downloads_url", "terms_url", "archive_sha256"}
        or not isinstance(archive_pins, dict)
        or source.get("source_id") != "tatoeba"
        or not _text(source.get("release"))
        or source.get("downloads_url") != "https://tatoeba.org/en/downloads"
        or source.get("terms_url") != "https://tatoeba.org/en/terms_of_use"
        or set(archive_pins) != ARCHIVES
        or any(
            not isinstance(pin, str) or HEX_SHA256.fullmatch(pin) is None
            for pin in archive_pins.values()
        )
        or languages.get("english") != "eng"
        or not isinstance(languages.get("translation"), str)
        or re.fullmatch(r"[a-z]{3}", languages["translation"]) is None
        or not isinstance(candidates.get("catalog_sha256"), str)
        or HEX_SHA256.fullmatch(candidates["catalog_sha256"]) is None
    ):
        raise ValueError("Invalid Tatoeba source manifest")
    by_key = {}
    for candidate in candidates["candidates"]:
        key = _candidate(candidate)
        if key in by_key:
            raise ValueError("Duplicate Tatoeba candidate identity")
        by_key[key] = candidate
    if (
        type(candidates.get("headword_count")) is not int
        or type(candidates.get("headwords_with_candidates")) is not int
        or type(candidates.get("headwords_without_candidates")) is not int
        or candidates["headword_count"] < 0
        or candidates["headwords_with_candidates"] < 0
        or candidates["headwords_without_candidates"] < 0
        or candidates["headwords_with_candidates"] != len({key[0] for key in by_key})
        or candidates["headwords_with_candidates"] + candidates["headwords_without_candidates"]
        != candidates["headword_count"]
    ):
        raise ValueError("Inconsistent Tatoeba candidate counts")
    if (
        not isinstance(decisions_doc, dict)
        or set(decisions_doc) != {"version", "status", "candidates_sha256", "decisions"}
        or decisions_doc["version"] != "tatoeba-sentence-review-v1"
        or decisions_doc["status"] != "ASSISTANT_PROVISIONAL"
        or decisions_doc["candidates_sha256"] != candidates_pin
        or not isinstance(decisions_doc["decisions"], list)
    ):
        raise ValueError("Incompatible Tatoeba review")
    seen = set()
    decisions = []
    accepted = []
    for entry in decisions_doc["decisions"]:
        if not isinstance(entry, dict) or set(entry) != REVIEW_FIELDS:
            raise ValueError("Invalid Tatoeba decision fields")
        key = (
            entry["headword"],
            entry["english_sentence_id"],
            entry["translation_sentence_id"],
        )
        candidate = by_key.get(key)
        if (
            candidate is None
            or key in seen
            or entry["sense_id"] not in candidate["candidate_sense_ids"]
            or entry["decision"] not in DECISION_STATES
            or entry["semantic_review"] not in SEMANTIC_STATES
            or entry["translation_review"] not in TRANSLATION_STATES
            or entry["rights_review"] not in RIGHTS_STATES
            or entry["suitability_review"] not in SUITABILITY_STATES
            or not _text(entry["review_note"])
        ):
            raise ValueError("Unknown, duplicate or incomplete Tatoeba decision")
        seen.add(key)
        states = (
            entry["semantic_review"],
            entry["translation_review"],
            entry["rights_review"],
            entry["suitability_review"],
        )
        positive = (
            "MATCHES_SENSE",
            "ACCURATE",
            "COMPATIBLE",
            "SUITABLE",
        )
        negative = (
            "MISMATCH",
            "INACCURATE",
            "INCOMPATIBLE",
            "UNSUITABLE",
        )
        if entry["decision"] == "ACCEPT" and states != positive:
            raise ValueError(
                "Acceptance requires semantic, translation, rights and suitability approval"
            )
        if entry["decision"] == "REJECT" and not any(
            state in negative for state in states
        ):
            raise ValueError("Rejection requires an explicit negative review")
        if entry["decision"] == "HOLD" and (
            any(state in negative for state in states)
            or not any(state == "UNREVIEWED" for state in states)
        ):
            raise ValueError("Hold requires pending review and no negative finding")
        decision = {
            "headword": key[0],
            "english_sentence_id": key[1],
            "translation_sentence_id": key[2],
            "sense_id": entry["sense_id"],
            "decision": entry["decision"],
            "semantic_review": entry["semantic_review"],
            "translation_review": entry["translation_review"],
            "rights_review": entry["rights_review"],
            "suitability_review": entry["suitability_review"],
            "review_note": entry["review_note"],
        }
        decisions.append(decision)
        if entry["decision"] == "ACCEPT":
            accepted.append(
                {
                    **candidate,
                    "sense_id": entry["sense_id"],
                    "review_note": entry["review_note"],
                    "status": "REVIEWED_ACCEPTED_PRIVATE_CANDIDATE",
                }
            )
    decisions.sort(
        key=lambda row: (
            row["headword"],
            row["english_sentence_id"],
            row["translation_sentence_id"],
        )
    )
    accepted.sort(
        key=lambda row: (
            row["headword"],
            row["english"]["sentence_id"],
            row["translation"]["sentence_id"],
        )
    )
    counts = {
        "candidate_count": len(by_key),
        "reviewed_count": len(decisions),
        "accepted_count": len(accepted),
        "rejected_count": sum(row["decision"] == "REJECT" for row in decisions),
        "hold_count": sum(row["decision"] == "HOLD" for row in decisions),
        "unreviewed_count": len(by_key) - len(decisions),
    }
    return {
        "version": VERSION,
        "status": "PRIVATE_REVIEW_SIDECAR",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "catalog_sha256": candidates["catalog_sha256"],
        "candidates_sha256": candidates_pin,
        "review_sha256": review_pin,
        "source": source,
        "language_codes": candidates["language_codes"],
        "counts": counts,
        "accepted": accepted,
        "decisions": decisions,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("candidates", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = review(
            args.candidates,
            args.candidates_sha256,
            args.review,
            args.review_sha256,
        )
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(_json_bytes(result))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Tatoeba review failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(
        f"Tatoeba review: {result['counts']['accepted_count']} accepted, "
        f"{result['counts']['rejected_count']} rejected, "
        f"{result['counts']['hold_count']} on hold."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
