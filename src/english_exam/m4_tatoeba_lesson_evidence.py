"""Extract private Tatoeba evidence for pinned unapproved lesson drafts."""

import argparse
import csv
import json
import sqlite3
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_affix_ledger import FILES, PROVISIONAL
from english_exam.m4_oewn_context_forms import TOKEN, digest
from english_exam.m4_tatoeba_candidates import extract_pairs
from english_exam.m4_tatoeba_coverage import CoverageProbe

LEDGER_PIN = FILES["ledger"][1]
ARCHIVES = {
    "detailed": (
        ("sentences_detailed.tar.bz2",),
        "5ad5ef5979280d0f2f9da8688ee08fbf0efcb522066e10d7ab0cb0eb7438bc2e",
    ),
    "links": (
        ("links.tar.bz2",),
        "255e8287edfe15b2157588798bdbfaeae43e49dce9cca7ea7c1db712acf49be0",
    ),
    "base": (
        ("sentences_base.tar.bz2",),
        "25a64b0489d487a4d5b6eec832b4590100936088d7b9d69df1d7626718346b65",
    ),
    "cc0": (
        ("sentences_CC0.tar.bz2", "sentencesCC0.tar.bz2"),
        "483274b89de5ffde1c82cfbb97ffed41cbd9372effaf2cb12ca57334e41e0537",
    ),
}
RELEASE = "OWNER_RELEASE_DATE_UNCONFIRMED"
LIMIT = 5


def lesson_targets(ledger):
    """Match spellings to draft IDs, including grammar and source-gap glosses."""
    if (
        ledger["version"] != "oewn-affix-review-ledger-r1"
        or ledger["status"] != PROVISIONAL
        or ledger["rights_status"] != "UNVERIFIED"
    ):
        raise ValueError("Invalid provisional ledger")
    targets = defaultdict(list)
    identities = set()
    for lesson in ledger["lesson_drafts"]:
        word = lesson["headword"]
        ident = lesson["lesson_id"]
        if (
            not isinstance(word, str)
            or word != word.lower()
            or TOKEN.fullmatch(word) is None
            or not isinstance(ident, str)
            or not ident.strip()
            or ident in identities
            or lesson["selected_sense_id"] is not None
            or lesson["status"] != "AUTHORED_PROVISIONAL_NOT_CATALOG"
        ):
            raise ValueError("Invalid provisional lesson target")
        identities.add(ident)
        targets[word].append(ident)
    if not targets:
        raise ValueError("No provisional lessons")
    return dict(targets)


def locate_archive(root, names, pin):
    """Reuse a matching captured archive; never download or replace it."""
    matches = sorted({path for name in names for path in root.rglob(name) if path.is_file()})
    for path in matches:
        if digest(path) == pin:
            return path
    raise ValueError("Pinned Tatoeba archive not found")


def build(ledger, paths, *, coverage_only=False):
    targets = lesson_targets(ledger)
    coverage = CoverageProbe(targets, ledger["lesson_drafts"]) if coverage_only else None
    result = extract_pairs(
        targets,
        paths["detailed"],
        ARCHIVES["detailed"][1],
        paths["links"],
        ARCHIVES["links"][1],
        paths["base"],
        ARCHIVES["base"][1],
        paths["cc0"],
        ARCHIVES["cc0"][1],
        RELEASE,
        "eng",
        "pes",
        LIMIT,
        coverage=coverage,
    )
    if coverage is not None:
        result.pop("candidates")
        return {
            "version": "tatoeba-coverage-diagnostics-r1",
            "status": "PRIVATE_DIAGNOSTICS_NOT_APPROVAL",
            "rights_status": "UNVERIFIED",
            "scope": "PRIVATE_RESEARCH_NOT_CATALOG",
            "ledger_sha256": LEDGER_PIN,
            "lesson_count": sum(map(len, targets.values())),
            "limitations": [
                "Exact spelling and regular-form probes do not establish meaning or POS.",
                "Regular forms are incomplete spelling hypotheses; no irregular forms validated.",
                "Sentence counts are unique by English ID; pair counts may share sentences.",
                "A pair can count for multiple headwords; per-word totals are not corpus totals.",
                "Any-direction links are diagnostic only; selection still requires a forward link.",
                "No source text, sentence IDs, usernames, or approvals are exported.",
            ],
            "coverage": coverage.report(),
            **result,
        }
    for row in result["candidates"]:
        row["candidate_lesson_ids"] = row.pop("candidate_target_ids")
        row["status"] = "NEEDS_BILINGUAL_AND_LESSON_MEANING_REVIEW"
        row["selected_lesson_id"] = None
    covered = {row["headword"] for row in result["candidates"]}
    return {
        "version": "tatoeba-provisional-lesson-evidence-v1",
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "rights_status": "UNVERIFIED",
        "scope": "PRIVATE_RESEARCH_NOT_CATALOG",
        "ledger_sha256": LEDGER_PIN,
        "lesson_count": sum(map(len, targets.values())),
        "headwords_without_pairs": sorted(set(targets) - covered),
        "limitations": [
            "Exact spelling is not lesson meaning or Sense identity.",
            "No lesson, translation, license, or semantic approval.",
            "Sentence ID order is not a teaching quality ranking.",
            "Exact archive hashes identify capture; release date unconfirmed.",
        ],
        **result,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--coverage-only", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.output.exists() or not args.archive_root.is_dir():
            raise ValueError("Expected new output and existing archive directory")
        if digest(args.ledger) != LEDGER_PIN:
            raise ValueError("Ledger digest mismatch")
        ledger = json.loads(args.ledger.read_bytes())
        targets = lesson_targets(ledger)
        if len(targets) != 57 or sum(map(len, targets.values())) != 62:
            raise ValueError("Pinned lesson count mismatch")
        paths = {
            key: locate_archive(args.archive_root, names, pin)
            for key, (names, pin) in ARCHIVES.items()
        }
        result = build(ledger, paths, coverage_only=args.coverage_only)
        if digest(args.ledger) != LEDGER_PIN or any(
            digest(paths[key]) != pin for key, (_, pin) in ARCHIVES.items()
        ):
            raise ValueError("Input changed during extraction")
        write_private(args.output, result)
    except (
        OSError,
        ValueError,
        TypeError,
        KeyError,
        csv.Error,
        tarfile.TarError,
        sqlite3.Error,
    ) as exc:
        detail = f": {exc}" if isinstance(exc, ValueError) else ""
        sys.stderr.write(
            f"Tatoeba lesson evidence failed ({type(exc).__name__}){detail}; check inputs.\n"
        )
        return 1
    print(
        json.dumps(
            {
                key: result[key]
                for key in (
                    "lesson_count",
                    "headword_count",
                    "headwords_with_candidates",
                    "headwords_without_candidates",
                    "pairs_examined",
                    "eligible_pairs",
                    "license_incompatible_pairs",
                    "pairs_missing_required_author_attribution",
                    "cc0_records_absent_from_detailed",
                    "ambiguous_or_invalid_headword_occurrences",
                    "candidate_count",
                )
            },
            sort_keys=True,
        )
    )
    if args.coverage_only:
        print("TATOEBA_COVERAGE_DIAGNOSTICS_R1_COMPLETE")
    else:
        print("TATOEBA_PROVISIONAL_LESSON_EVIDENCE_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
