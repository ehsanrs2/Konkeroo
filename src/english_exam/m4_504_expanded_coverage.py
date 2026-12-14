"""Aggregate 504 overlap with pinned corpus, source forms and provisional lessons."""

import argparse
import hashlib
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_affix_ledger import FILES
from english_exam.m4_oewn_context_forms import TOKEN, digest
from english_exam.m4_oewn_derivation import COVERAGE_PIN
from english_exam.m4_oewn_exam_surface import NONKID_PIN, ranks_by_word
from english_exam.m4_openjam_504_candidates import OPENJAM_COMMIT, PINNED_BLOBS, _json, _read_pinned

BANK_PIN = "aa7855a83eee4021c99a31f1144603f81c242a7acb874808a56c011d90892808"


def headwords(book):
    """Only the fixed headword layer, not definitions or example sentences."""
    if book["version"] != "1.0" or len(book["words"]) != 504:
        raise ValueError("Unexpected 504 inventory")
    words = set()
    for i, row in enumerate(book["words"]):
        word = row["english"]
        if (
            set(row) != {"english", "group", "order"}
            or word != word.lower()
            or TOKEN.fullmatch(word) is None
            or word in words
            or row["group"] != f"lesson-{i // 12 + 1}"
            or row["order"] != i % 12 + 1
        ):
            raise ValueError("Invalid 504 inventory row")
        words.add(word)
    return words


def base_links(row, words):
    """Distinguish exact recorded form links from regular hypotheses."""
    attested, regular = set(), set()
    surface = row["exam_surface_features"]["token"]
    for entry in row["entries"]:
        lemma = entry["lemma"]
        if lemma not in words or lemma == surface:
            continue
        for evidence in entry["evidence"]:
            if evidence["kind"] == "OEWN_FORM" and evidence.get("exact_spelling") is True:
                attested.add(lemma)
            if evidence["kind"] == "REGULAR_HYPOTHESIS" and evidence["base"] == lemma:
                regular.add(lemma)
    return attested, regular


def build(words, coverage, nonkid, ledger, bank):
    rows = coverage["rows"]
    observed = {r["exam_surface_features"]["token"] for r in rows}
    if len(observed) != len(rows):
        raise ValueError("Duplicate exam surface")
    exact = words & observed
    attested_bases, regular_bases = set(), set()
    groups = defaultdict(Counter)
    nonkid_bands = defaultdict(Counter)
    for row in rows:
        feature = row["exam_surface_features"]
        attested, regular = base_links(row, words)
        attested_bases.update(attested)
        regular_bases.update(regular)
        if feature["token"] in exact:
            group = "EXACT_504_SURFACE"
        elif attested:
            group = "ATTESTED_504_FORM_CANDIDATE"
        elif regular:
            group = "REGULAR_504_HYPOTHESIS"
        else:
            group = "NO_504_LINK"
        groups[group]["types"] += 1
        groups[group]["occurrences"] += feature["count"]
        if row["nonkid_surface_ranks"]:
            nonkid_bands[group]["types"] += 1
            nonkid_bands[group]["occurrences"] += feature["count"]

    extra_attested = attested_bases - exact
    extra_regular = regular_bases - exact - extra_attested
    headword_groups = {
        "exact_observed": len(exact),
        "additional_attested_base_candidates": len(extra_attested),
        "additional_regular_base_hypotheses": len(extra_regular),
        "without_observed_or_form_link": len(words - exact - extra_attested - extra_regular),
    }
    reviewed_forms = {r["identity"][0] for r in ledger["reviews"]}
    reviewed_bases = {r["identity"][1] for r in ledger["reviews"]}
    draft_targets = {l["headword"] for l in ledger["lesson_drafts"]}
    existing_targets = {l["target"] for l in bank["lessons"]}
    nonkid_words = set(ranks_by_word(nonkid))
    return {
        "version": "504-expanded-coverage-audit-v1",
        "status": "DESCRIPTIVE_UNREVIEWED_PRIVATE",
        "rights_status": "UNVERIFIED",
        "headword_count": len(words),
        "headword_partitions": headword_groups,
        "exam_surface_partitions": {k: dict(v) for k, v in sorted(groups.items())},
        "exam_surface_partitions_also_nonkid_exact": {
            k: dict(nonkid_bands[k]) for k in sorted(groups)
        },
        "headword_membership_counts": {
            "nonkid_exact": len(words & nonkid_words),
            "r1_bank_target": len(words & existing_targets),
            "affix_provisional_form": len(words & reviewed_forms),
            "affix_provisional_base": len(words & reviewed_bases),
            "affix_provisional_lesson_target": len(words & draft_targets),
            "affix_lesson_target_outside_r1_bank": len((words & draft_targets) - existing_targets),
        },
        "limitations": [
            "All membership is spelling-level; not a contextual Sense match.",
            "Attested form and regular hypotheses are not approved lemma or mastery links.",
            "No frequency aggregation by proposed base; partitions count each surface once.",
            "Provisional lesson membership is not existing curriculum coverage.",
        ],
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("book", "coverage", "nonkid", "ledger", "bank", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        book_raw, manifest = _read_pinned("book_words", args.book)
        inputs = {
            "coverage": (args.coverage, COVERAGE_PIN),
            "nonkid": (args.nonkid, NONKID_PIN),
            "ledger": (args.ledger, FILES["ledger"][1]),
            "bank": (args.bank, BANK_PIN),
        }
        data = {}
        for key, (path, pin) in inputs.items():
            raw = path.read_bytes()
            if hashlib.sha256(raw).hexdigest() != pin:
                raise ValueError("Input digest mismatch")
            data[key] = json.loads(raw)
        result = build(headwords(_json(book_raw)), **data)
        exact = result["exam_surface_partitions"]["EXACT_504_SURFACE"]
        if exact != {"types": 141, "occurrences": 516}:
            raise ValueError("Earlier pinned 504 surface baseline mismatch")
        if (
            any(digest(path) != pin for path, pin in inputs.values())
            or digest(args.book) != manifest["sha256"]
        ):
            raise ValueError("Input changed during audit")
        result["source"] = {
            "openjam_commit": OPENJAM_COMMIT,
            "book_words_git_blob_sha1": PINNED_BLOBS["book_words"],
            "book_words_sha256": manifest["sha256"],
        }
        result["source_sha256s"] = {key: pin for key, (_, pin) in inputs.items()}
        write_private(args.output, result)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        sys.stderr.write(f"504 expanded audit failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(json.dumps(result, sort_keys=True))
    print("EXPANDED_504_COVERAGE_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
