"""Validate a private supplemental sense catalog without adopting learning units."""

import argparse
import os
import re
import sys
from pathlib import Path

from english_exam.m4_context_bank import _index, _load, _span
from english_exam.m4_corpus_profile import tokens
from english_exam.m4_supplemental_overlap import _headwords
from english_exam.m4_unit_lexical_profile import _json_bytes

VERSION = "supplemental-sense-catalog-v1"
KEYS = ("artifact_sha256", "unit_id")
POS = {"Noun", "Verb", "Adjective", "Adverb"}
SENSE_FIELDS = {
    "sense_id",
    "headword",
    "pos",
    "meaning_fa",
    "study",
    "study_fa",
    "practice",
    "practice_fa",
    "origin",
    "bank_link",
}


def _text(value):
    return isinstance(value, str) and bool(value.strip())


def _normalized(value):
    return " ".join(value.casefold().split())


def _sources(inputs):
    memberships = {}
    sources = []
    ids = set()
    pins = set()
    for path, pin in inputs:
        source = _load(path, pin)
        words = _headwords(source)
        if (
            source["rights_status"] != "LOCAL_ANALYSIS_REVIEWED"
            or source["source_id"] in ids
            or pin in pins
        ):
            raise ValueError("Expected distinct locally reviewed source inventories")
        ids.add(source["source_id"])
        pins.add(pin)
        sources.append(
            {
                "source_id": source["source_id"],
                "revision": source["revision"],
                "sha256": pin,
                "declared_rights_status": source["rights_status"],
            }
        )
        for word in words:
            memberships.setdefault(word, []).append(pin)
    if not sources:
        raise ValueError("Expected source inventories")
    return sorted(sources, key=lambda row: row["source_id"]), memberships, pins


def _bank(path, pin):
    value = _load(path, pin)
    if (
        value["version"] != "context-lesson-bank-v1"
        or value["status"] != "ASSISTANT_PROVISIONAL"
    ):
        raise ValueError("Expected previously validated provisional bank")
    rows = _index(value["lessons"], KEYS)
    if not rows or len(rows) != value["lesson_count"]:
        raise ValueError("Invalid bank coverage")
    return rows, value["snapshot_sha256"]


def _link(link, bank, sense, used):
    if link is None:
        return None
    if not isinstance(link, dict) or set(link) != {*KEYS, "review_note"}:
        raise ValueError("Invalid proposed bank link")
    key = tuple(link[field] for field in KEYS)
    row = bank.get(key)
    if (
        row is None
        or key in used
        or row["target"] != sense["headword"]
        or row["pos"] != sense["pos"]
        or not _text(link["review_note"])
    ):
        raise ValueError("Invalid or repeated bank link")
    used.add(key)
    return {
        **link,
        "cluster_id": row["cluster_id"],
        "prompt_sha256": row["prompt_sha256"],
        "status": "PROPOSED_ONLY",
    }


def catalog(source_inputs, bank_path, bank_pin, review_path, review_pin):
    """Build a provisional sidecar; exact spelling does not establish sense identity."""
    sources, memberships, pins = _sources(source_inputs)
    bank, snapshot = _bank(bank_path, bank_pin)
    review = _load(review_path, review_pin)
    if (
        set(review) != {"version", "status", "source_sha256s", "bank_sha256", "senses"}
        or review["version"] != "supplemental-sense-review-v1"
        or review["status"] != "ASSISTANT_PROVISIONAL"
        or review["bank_sha256"] != bank_pin
        or not isinstance(review["source_sha256s"], list)
        or sorted(review["source_sha256s"]) != sorted(pins)
        or not isinstance(review["senses"], list)
        or not review["senses"]
    ):
        raise ValueError("Incompatible catalog review")
    ids = set()
    glosses = set()
    examples = set()
    links = set()
    senses = []
    for sense in review["senses"]:
        if not isinstance(sense, dict) or set(sense) != SENSE_FIELDS:
            raise ValueError("Invalid sense fields")
        ident, word, pos = (sense[field] for field in ("sense_id", "headword", "pos"))
        if (
            not isinstance(ident, str)
            or re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", ident) is None
            or ident in ids
            or not isinstance(word, str)
            or tokens(word) != [word]
            or word not in memberships
            or pos not in POS
            or sense["origin"] != "AUTHORED_PROVISIONAL"
            or any(
                not _text(sense[field])
                for field in ("meaning_fa", "study", "study_fa", "practice", "practice_fa")
            )
        ):
            raise ValueError("Invalid sense identity or authored content")
        gloss = (word, pos, _normalized(sense["meaning_fa"]))
        if gloss in glosses:
            raise ValueError("Repeated proposed sense gloss")
        ids.add(ident)
        glosses.add(gloss)
        spans = {}
        for field in ("study", "practice"):
            sentence = sense[field]
            normalized = _normalized(sentence)
            if normalized in examples:
                raise ValueError("Repeated example sentence")
            examples.add(normalized)
            spans[f"{field}_span"] = _span(sentence, word)
        senses.append(
            {
                **sense,
                **spans,
                "headword_source_sha256s": sorted(memberships[word]),
                "bank_link": _link(sense["bank_link"], bank, sense, links),
            }
        )
    return {
        "version": VERSION,
        "status": "ASSISTANT_PROVISIONAL",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "snapshot_sha256": snapshot,
        "bank_sha256": bank_pin,
        "review_sha256": review_pin,
        "sources": sources,
        "sense_count": len(senses),
        "distinct_headwords": len({sense["headword"] for sense in senses}),
        "proposed_bank_links": len(links),
        "senses": sorted(senses, key=lambda sense: sense["sense_id"]),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", nargs=2, action="append", required=True, metavar=("PATH", "SHA"))
    for name in ("bank", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = catalog(
            [(Path(path), pin) for path, pin in args.source],
            args.bank,
            args.bank_sha256,
            args.review,
            args.review_sha256,
        )
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(_json_bytes(result))
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Supplemental catalog failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(f"Private provisional senses: {result['sense_count']}; no learning units created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
