"""Extract private original English examples for unapproved lesson drafts."""

import argparse
import csv
import json
import sqlite3
import sys
import tarfile
from collections import defaultdict
from contextlib import closing
from pathlib import Path

from english_exam.m4_nonkid_import import write_private
from english_exam.m4_oewn_context_forms import digest
from english_exam.m4_tatoeba_candidates import (
    DOWNLOADS_URL,
    TERMS_URL,
    _digest,
    _license,
    _load_sentence_records,
    _sentence_url,
    _source_span,
    _target_words,
)
from english_exam.m4_tatoeba_lesson_evidence import (
    ARCHIVES,
    LEDGER_PIN,
    LIMIT,
    RELEASE,
    lesson_targets,
    locate_archive,
)
from english_exam.m4_tatoeba_pedagogical_ranker import VERSION as RANKING_VERSION
from english_exam.m4_tatoeba_pedagogical_ranker import rank_lessons
from english_exam.m4_tatoeba_sense_ranker import VERSION as SENSE_VERSION
from english_exam.m4_tatoeba_sense_ranker import rank_senses

ARCHIVE_KEYS = ("detailed", "base", "cc0")
COUNT_FIELDS = (
    "matching_english_records",
    "non_original_records",
    "missing_attribution_records",
    "invalid_context_records",
    "duplicate_context_records",
    "valid_records_before_limit",
    "excluded_by_limit",
    "retained_records",
)


def build(ledger, paths, *, ranked=False, profiles=None):
    """Keep original English examples, with no inferred translation or Sense."""
    ranked = ranked or profiles is not None
    targets = lesson_targets(ledger)
    pins = {key: _digest(paths[key], ARCHIVES[key][1]) for key in ARCHIVE_KEYS}
    counts = {word: dict.fromkeys(COUNT_FIELDS, 0) for word in sorted(targets)}
    selected = defaultdict(list)
    seen = defaultdict(set)
    with closing(sqlite3.connect(":memory:")) as con:
        unmatched = _load_sentence_records(
            con, paths["detailed"], paths["base"], paths["cc0"], {"eng"}
        )
        rows = con.execute(
            "SELECT id, text, username, date_modified, base_id, is_cc0 FROM sentence ORDER BY id"
        )
        for ident, sentence, author, modified, base, cc0 in rows:
            for word in sorted(_target_words(sentence, targets)):
                row = counts[word]
                row["matching_english_records"] += 1
                if base != 0:
                    row["non_original_records"] += 1
                    continue
                license_data = _license(bool(cc0), author)
                if license_data is None:
                    row["missing_attribution_records"] += 1
                    continue
                try:
                    span = _source_span(sentence, word)
                except ValueError:
                    row["invalid_context_records"] += 1
                    continue
                normalized = " ".join(sentence.casefold().split())
                if normalized in seen[word]:
                    row["duplicate_context_records"] += 1
                    continue
                seen[word].add(normalized)
                row["valid_records_before_limit"] += 1
                if not ranked and len(selected[word]) >= LIMIT:
                    row["excluded_by_limit"] += 1
                    continue
                row["retained_records"] += 1
                selected[word].append(
                    {
                        "headword": word,
                        "candidate_lesson_ids": sorted(targets[word]),
                        "selected_lesson_id": None,
                        "english": {
                            "sentence_id": ident,
                            "text": sentence,
                            "headword_span": span,
                            "author": license_data["author"],
                            "date_modified": modified,
                            "url": _sentence_url(ident),
                            "license": license_data,
                            "base_id": base,
                        },
                        "translation": None,
                        "translation_status": "NEEDS_NEW_PERSIAN_TRANSLATION",
                        "status": "NEEDS_LESSON_MEANING_AND_RIGHTS_REVIEW",
                    }
                )
    candidates = [row for word in sorted(selected) for row in selected[word]]
    rankings = None
    if ranked:
        if profiles is None:
            rankings, retained = rank_lessons(ledger, candidates, LIMIT)
        else:
            rankings, retained = rank_senses(ledger, candidates, profiles, LIMIT)
            # Preserve the original ID-order and structural shortlists.
            _, structural = rank_lessons(ledger, candidates, LIMIT)
            retained.update(structural)
            retained.update(
                (word, row["english"]["sentence_id"])
                for word, rows in selected.items()
                for row in rows[:LIMIT]
            )
        candidates = [
            row
            for row in candidates
            if (row["headword"], row["english"]["sentence_id"]) in retained
        ]
        for word, row in counts.items():
            row["retained_records"] = sum(1 for target, _ in retained if target == word)
            row["excluded_by_limit"] = row["valid_records_before_limit"] - row["retained_records"]
    report = {
        "version": "tatoeba-original-english-lesson-evidence-v1",
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "scope": "PRIVATE_RESEARCH_NOT_CATALOG",
        "rights_status": "UNVERIFIED",
        "ledger_sha256": LEDGER_PIN,
        "source": {
            "source_id": "tatoeba",
            "release": RELEASE,
            "downloads_url": DOWNLOADS_URL,
            "terms_url": TERMS_URL,
            "archive_sha256": {
                "sentences_detailed": pins["detailed"],
                "sentences_base": pins["base"],
                "sentences_cc0": pins["cc0"],
            },
        },
        "language_codes": {"english": "eng", "intended_translation": "pes"},
        "lesson_count": sum(map(len, targets.values())),
        "headword_count": len(targets),
        "headwords_with_candidates": len(selected),
        "headwords_without_candidates": len(targets) - len(selected),
        "headwords_without_examples": sorted(set(targets) - set(selected)),
        "candidate_count": len(candidates),
        "max_per_headword": LIMIT,
        "cc0_records_absent_from_detailed": unmatched,
        "coverage_by_headword": counts,
        "candidates": candidates,
        "limitations": [
            "Only original English records (base ID zero); no Links archive needed.",
            "Exact token matching is not Sense identity or semantic approval.",
            "Whitespace and case normalized for deduplication only; source text unchanged.",
            "Sentence ID order is deterministic, not a quality ranking.",
            "No Persian translation, rights certification or catalog acceptance.",
            "Exact archive hashes identify capture; release date unconfirmed.",
        ],
    }
    if ranked:
        report["version"] = "tatoeba-ranked-english-lesson-evidence-v1"
        del report["max_per_headword"]
        report["max_per_lesson"] = LIMIT
        report["ranking_version"] = RANKING_VERSION
        report["lesson_rankings"] = rankings
        report["lesson_shortlist_count"] = sum(row["shortlist_count"] for row in rankings)
        report["lessons_with_shortlists"] = sum(bool(row["shortlist"]) for row in rankings)
        report["lessons_without_shortlists"] = [
            row["lesson_id"] for row in rankings if not row["shortlist"]
        ]
        report["limitations"][3] = (
            "Per-lesson heuristic shortlist uses authored context token overlap, length, "
            "boundary proxy and lexical diversity; no validated semantic or quality score."
        )
        report["limitations"].append(
            "Counts refer to distinct headword/sentence rows; lesson shortlists can share rows."
        )
    if profiles is not None:
        report["version"] = "tatoeba-sense-evidence-report-v1"
        report["ranking_version"] = SENSE_VERSION
        report["limitations"].append(
            "Candidate table preserves both baselines; only lesson shortlists use lexical gates."
        )
        report["limitations"].append(
            "Explicit provisional phrase profiles are not POS or sense verification."
        )
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ledger", type=Path, required=True)
    parser.add_argument("--archive-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--ranked", action="store_true", help="Rank before the per-lesson cap")
    parser.add_argument("--sense-profiles", type=Path)
    args = parser.parse_args(argv)
    try:
        if args.output.exists():
            raise ValueError("Expected new output; output already exists")
        if not args.archive_root.is_dir():
            raise ValueError("Expected existing archive directory")
        if digest(args.ledger) != LEDGER_PIN:
            raise ValueError("Ledger digest mismatch")
        ledger = json.loads(args.ledger.read_bytes())
        targets = lesson_targets(ledger)
        if len(targets) != 57 or sum(map(len, targets.values())) != 62:
            raise ValueError("Pinned lesson count mismatch")
        paths = {key: locate_archive(args.archive_root, *ARCHIVES[key]) for key in ARCHIVE_KEYS}
        profiles = None
        if args.sense_profiles is not None:
            profile_bytes = args.sense_profiles.read_bytes()
            profiles = json.loads(profile_bytes)
            if not isinstance(profiles, dict):
                raise TypeError("Expected lesson profile mapping")
            for profile in profiles.values():
                if not isinstance(profile, dict) or set(profile) != {"positive", "competing"}:
                    raise ValueError("Invalid evidence profile")
                for phrases in profile.values():
                    if not isinstance(phrases, list) or not all(
                        isinstance(phrase, str) and phrase.strip() for phrase in phrases
                    ):
                        raise ValueError("Invalid evidence phrases")
        result = build(ledger, paths, ranked=args.ranked, profiles=profiles)
        if args.sense_profiles is not None:
            if args.sense_profiles.read_bytes() != profile_bytes:
                raise ValueError("Evidence profiles changed during extraction")
            result["profile_sha256"] = digest(args.sense_profiles)
        if digest(args.ledger) != LEDGER_PIN or any(
            digest(paths[key]) != ARCHIVES[key][1] for key in ARCHIVE_KEYS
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
            f"Tatoeba English evidence failed ({type(exc).__name__}){detail}; check inputs.\n"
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
                    "candidate_count",
                    "cc0_records_absent_from_detailed",
                )
            },
            sort_keys=True,
        )
    )
    if args.sense_profiles is not None:
        print("TATOEBA_SENSE_EVIDENCE_R1_COMPLETE")
    elif args.ranked:
        print("TATOEBA_RANKED_ENGLISH_LESSON_EVIDENCE_R1_COMPLETE")
    else:
        print("TATOEBA_ORIGINAL_ENGLISH_LESSON_EVIDENCE_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
