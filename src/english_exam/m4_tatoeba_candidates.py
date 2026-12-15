"""Extract private, attribution-preserving Tatoeba sentence-pair candidates."""

import argparse
import csv
import hashlib
import io
import os
import re
import sqlite3
import sys
import tarfile
from collections import defaultdict
from pathlib import Path

from english_exam.m4_context_bank import TOKEN, _load, _span
from english_exam.m4_unit_lexical_profile import _json_bytes

VERSION = "tatoeba-sentence-candidates-v1"
CC_BY = {
    "id": "CC BY 2.0 FR",
    "url": "https://creativecommons.org/licenses/by/2.0/fr/",
    "attribution_required": True,
}
CC0 = {
    "id": "CC0 1.0",
    "url": "https://creativecommons.org/publicdomain/zero/1.0/",
    "attribution_required": False,
}
TATOEBA_URL = "https://tatoeba.org/en/sentences/show/"
DOWNLOADS_URL = "https://tatoeba.org/en/downloads"
TERMS_URL = "https://tatoeba.org/en/terms_of_use"
LANGUAGE = re.compile(r"[a-z]{3}")
POS = {"Noun", "Verb", "Adjective", "Adverb"}


def _source_span(sentence, target):
    """Validate a trimmed view while mapping token offsets to the exact source."""
    leading = len(sentence) - len(sentence.lstrip())
    start, end = _span(sentence.strip(), target)
    return [start + leading, end + leading]


def _digest(path, expected):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    actual = digest.hexdigest()
    if actual != expected:
        raise ValueError("Input digest mismatch")
    return actual


def _rows(path, columns):
    with tarfile.open(path, "r:bz2") as archive:
        members = [
            member
            for member in archive.getmembers()
            if member.isfile() and Path(member.name).suffix.lower() in (".csv", ".tsv")
        ]
        if len(members) != 1:
            raise ValueError("Expected one TSV data file per Tatoeba archive")
        extracted = archive.extractfile(members[0])
        if extracted is None:
            raise ValueError("Cannot read Tatoeba archive member")
        with io.TextIOWrapper(extracted, encoding="utf-8", newline="") as stream:
            reader = csv.reader(stream, delimiter="\t")
            for row in reader:
                if len(row) != columns:
                    raise ValueError("Unexpected Tatoeba TSV row shape")
                yield row


def _sentence_url(sentence_id):
    return f"{TATOEBA_URL}{sentence_id}"


def _normalize_author(author):
    if not isinstance(author, str):
        return None
    normalized_author = author.strip()
    return None if normalized_author in {"", r"\N"} else normalized_author


def _license(is_cc0, author):
    license_data = CC0 if is_cc0 else CC_BY
    normalized_author = _normalize_author(author)
    if license_data["attribution_required"] and normalized_author is None:
        return None
    return {
        **license_data,
        "author": normalized_author,
    }


def extract_candidates(
    catalog_path,
    catalog_pin,
    detailed_path,
    detailed_pin,
    links_path,
    links_pin,
    base_path,
    base_pin,
    cc0_path,
    cc0_pin,
    source_release,
    source_language,
    translation_language,
    max_per_headword=5,
):
    """Build a bounded candidate packet; never approve or import a sentence."""
    if (
        not isinstance(source_release, str)
        or not source_release.strip()
        or not isinstance(source_language, str)
        or not isinstance(translation_language, str)
        or LANGUAGE.fullmatch(source_language) is None
        or LANGUAGE.fullmatch(translation_language) is None
        or source_language != "eng"
        or source_language == translation_language
        or type(max_per_headword) is not int
        or not 1 <= max_per_headword <= 50
    ):
        raise ValueError("Invalid Tatoeba release, language or candidate limit")
    catalog = _load(catalog_path, catalog_pin)
    if (
        not isinstance(catalog, dict)
        or catalog.get("version") != "supplemental-sense-catalog-v1"
        or catalog.get("status") != "ASSISTANT_PROVISIONAL"
        or catalog.get("scope") != "PRIVATE_AUTHORING_ONLY"
        or type(catalog.get("sense_count")) is not int
        or not isinstance(catalog.get("senses"), list)
        or len(catalog["senses"]) != catalog["sense_count"]
        or not catalog["senses"]
    ):
        raise ValueError("Invalid supplemental sense catalog")
    headwords = defaultdict(list)
    sense_ids = set()
    for sense in catalog["senses"]:
        if (
            not isinstance(sense, dict)
            or not isinstance(sense.get("sense_id"), str)
            or not sense["sense_id"].strip()
            or sense["sense_id"] in sense_ids
            or not isinstance(sense.get("headword"), str)
            or not sense["headword"].islower()
            or sense.get("pos") not in POS
        ):
            raise ValueError("Invalid supplemental sense identity")
        sense_ids.add(sense["sense_id"])
        headwords[sense["headword"]].append(sense["sense_id"])

    result = extract_pairs(
        headwords,
        detailed_path,
        detailed_pin,
        links_path,
        links_pin,
        base_path,
        base_pin,
        cc0_path,
        cc0_pin,
        source_release,
        source_language,
        translation_language,
        max_per_headword,
    )
    for row in result["candidates"]:
        row["candidate_sense_ids"] = row.pop("candidate_target_ids")
    return {
        "version": VERSION,
        "status": "CANDIDATE_NEEDS_SEMANTIC_REVIEW",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "catalog_sha256": catalog_pin,
        **result,
    }


COVERAGE_FIELDS = (
    "english_sentences",
    "linked_english_sentences",
    "linked_pairs",
    "direct_pairs",
    "reverse_direct_pairs",
    "other_lineage_pairs",
    "license_incompatible_pairs",
    "missing_attribution_pairs",
    "eligible_direct_pairs",
    "invalid_context_pairs",
    "valid_pairs_before_limit",
    "retained_pairs",
    "excluded_by_limit",
)


def _target_words(sentence, headwords):
    return {match.group().lower() for match in TOKEN.finditer(sentence)} & headwords.keys()


def _coverage_counts(con, headwords, source_language):
    """Count exact-token evidence without emitting sentence text or identifiers."""
    counts = {word: dict.fromkeys(COVERAGE_FIELDS, 0) for word in sorted(headwords)}
    for (sentence,) in con.execute("SELECT text FROM sentence WHERE lang=?", (source_language,)):
        for word in _target_words(sentence, headwords):
            counts[word]["english_sentences"] += 1

    pairs = con.execute(
        """
        SELECT e.id, e.text, e.base_id, p.id, p.base_id,
               e.is_cc0, p.is_cc0, e.username, p.username
        FROM sentence_link l
        JOIN sentence e ON e.id=l.english_id
        JOIN sentence p ON p.id=l.translation_id
        ORDER BY e.id, p.id
        """
    )
    previous_id = None
    words = set()
    for eid, sentence, ebase, pid, pbase, ecc0, pcc0, eauthor, pauthor in pairs:
        if eid != previous_id:
            words = _target_words(sentence, headwords)
            for word in words:
                counts[word]["linked_english_sentences"] += 1
            previous_id = eid
        for word in words:
            row = counts[word]
            row["linked_pairs"] += 1
            if ebase != 0 or pbase != eid:
                if pbase == 0 and ebase == pid:
                    row["reverse_direct_pairs"] += 1
                else:
                    row["other_lineage_pairs"] += 1
                continue
            row["direct_pairs"] += 1
            if not ecc0 and pcc0:
                row["license_incompatible_pairs"] += 1
                continue
            if _license(bool(ecc0), eauthor) is None or _license(bool(pcc0), pauthor) is None:
                row["missing_attribution_pairs"] += 1
                continue
            row["eligible_direct_pairs"] += 1
            try:
                _source_span(sentence, word)
            except ValueError:
                row["invalid_context_pairs"] += 1
                continue
            row["valid_pairs_before_limit"] += 1
    return counts


def extract_pairs(
    headwords,
    detailed_path,
    detailed_pin,
    links_path,
    links_pin,
    base_path,
    base_pin,
    cc0_path,
    cc0_pin,
    source_release,
    source_language,
    translation_language,
    max_per_headword,
    *,
    coverage=False,
):
    """Shared private scanner; callers separately validate target identity contracts."""
    pins = {
        "sentences_detailed": _digest(detailed_path, detailed_pin),
        "links": _digest(links_path, links_pin),
        "sentences_base": _digest(base_path, base_pin),
        "sentences_cc0": _digest(cc0_path, cc0_pin),
    }
    con = sqlite3.connect(":memory:")
    con.execute("PRAGMA temp_store=MEMORY")
    con.executescript(
        """
        CREATE TABLE sentence (
            id INTEGER PRIMARY KEY,
            lang TEXT NOT NULL,
            text TEXT NOT NULL,
            username TEXT NOT NULL,
            date_added TEXT NOT NULL,
            date_modified TEXT NOT NULL,
            base_id INTEGER,
            base_seen INTEGER NOT NULL DEFAULT 0,
            is_cc0 INTEGER NOT NULL DEFAULT 0
        );
        CREATE TABLE sentence_link (
            english_id INTEGER NOT NULL,
            translation_id INTEGER NOT NULL,
            PRIMARY KEY (english_id, translation_id)
        );
        """
    )
    try:
        languages = {source_language, translation_language}
        for row_number, row in enumerate(_rows(detailed_path, 6), start=1):
            raw_id, lang, text, username, date_added, date_modified = row
            if lang not in languages:
                continue
            try:
                sentence_id = int(raw_id)
            except ValueError as exc:
                raise ValueError(
                    f"Invalid Tatoeba sentence ID at detailed row {row_number}"
                ) from exc
            if sentence_id <= 0:
                raise ValueError(f"Non-positive Tatoeba sentence ID at detailed row {row_number}")
            if not text.strip():
                raise ValueError(
                    "Empty Tatoeba sentence text at detailed row "
                    f"{row_number}, sentence {sentence_id}, language {lang}"
                )
            con.execute(
                """
                INSERT INTO sentence(id, lang, text, username, date_added, date_modified)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (sentence_id, lang, text, username, date_added, date_modified),
            )

        selected_ids = {row[0] for row in con.execute("SELECT id FROM sentence")}
        english_ids = {
            row[0]
            for row in con.execute("SELECT id FROM sentence WHERE lang=?", (source_language,))
        }
        translation_ids = {
            row[0]
            for row in con.execute("SELECT id FROM sentence WHERE lang=?", (translation_language,))
        }
        for raw_id, raw_base in _rows(base_path, 2):
            sentence_id = int(raw_id)
            if sentence_id not in selected_ids:
                continue
            if raw_base == r"\N":
                base_id = None
            else:
                base_id = int(raw_base)
                if base_id < 0:
                    raise ValueError("Invalid Tatoeba base ID")
            updated = con.execute(
                "UPDATE sentence SET base_id=?, base_seen=1 WHERE id=? AND base_seen=0",
                (base_id, sentence_id),
            ).rowcount
            if (
                updated == 0
                and con.execute("SELECT 1 FROM sentence WHERE id=?", (sentence_id,)).fetchone()
            ):
                raise ValueError("Duplicate Tatoeba base record")

        missing_base = con.execute("SELECT COUNT(*) FROM sentence WHERE base_seen=0").fetchone()[0]
        if missing_base:
            raise ValueError("Missing Tatoeba base records for selected languages")

        cc0_records_absent_from_detailed = 0
        for row_number, row in enumerate(_rows(cc0_path, 4), start=1):
            raw_id, lang, text, _modified = row
            if lang not in languages:
                continue
            try:
                sentence_id = int(raw_id)
            except ValueError as exc:
                raise ValueError(f"Invalid CC0 sentence ID at row {row_number}") from exc
            if sentence_id <= 0:
                raise ValueError(
                    f"Non-positive CC0 sentence ID at row {row_number}, sentence {sentence_id}"
                )
            detailed_row = con.execute(
                "SELECT lang, text FROM sentence WHERE id=?", (sentence_id,)
            ).fetchone()
            if detailed_row is None:
                # Tatoeba exports are generated independently, not as one atomic snapshot.
                # A CC0 row absent from Detailed cannot enter this candidate corpus.
                cc0_records_absent_from_detailed += 1
                continue
            detailed_lang, detailed_text = detailed_row
            if detailed_lang != lang:
                raise ValueError(
                    "CC0 language mismatch with detailed export at "
                    f"CC0 row {row_number}, sentence {sentence_id}: "
                    f"CC0 {lang}, detailed {detailed_lang}"
                )
            if detailed_text != text:
                raise ValueError(
                    "CC0 text mismatch with detailed export at "
                    f"CC0 row {row_number}, sentence {sentence_id}"
                )
            con.execute("UPDATE sentence SET is_cc0=1 WHERE id=?", (sentence_id,))

        for raw_english_id, raw_translation_id in _rows(links_path, 2):
            english_id = int(raw_english_id)
            translation_id = int(raw_translation_id)
            if english_id in english_ids and translation_id in translation_ids:
                con.execute(
                    "INSERT OR IGNORE INTO sentence_link VALUES (?, ?)",
                    (english_id, translation_id),
                )

        counts = _coverage_counts(con, headwords, source_language) if coverage else None
        pairs = con.execute(
            """
            SELECT e.id, e.text, e.username, e.date_modified, e.is_cc0,
                   p.id, p.text, p.username, p.date_modified, p.is_cc0
            FROM sentence_link l
            JOIN sentence e ON e.id=l.english_id
            JOIN sentence p ON p.id=l.translation_id
            WHERE e.base_id=0 AND p.base_id=e.id
            ORDER BY e.id, p.id
            """
        )
        selected = defaultdict(list)
        pairs_examined = 0
        license_mismatch = 0
        missing_attribution = 0
        eligible_pairs = 0
        ambiguous_occurrences = 0
        for row in pairs:
            (
                english_id,
                english_text,
                english_author,
                english_modified,
                english_cc0,
                translation_id,
                translation_text,
                translation_author,
                translation_modified,
                translation_cc0,
            ) = row
            pairs_examined += 1
            if not english_cc0 and translation_cc0:
                license_mismatch += 1
                continue
            english_license = _license(bool(english_cc0), english_author)
            translation_license = _license(bool(translation_cc0), translation_author)
            if english_license is None or translation_license is None:
                missing_attribution += 1
                continue
            if not translation_text.strip():
                continue
            eligible_pairs += 1
            words = _target_words(english_text, headwords)
            for word in sorted(words):
                try:
                    span = _source_span(english_text, word)
                except ValueError:
                    ambiguous_occurrences += 1
                    continue
                if len(selected[word]) >= max_per_headword:
                    continue
                selected[word].append(
                    {
                        "headword": word,
                        "candidate_target_ids": sorted(headwords[word]),
                        "english": {
                            "sentence_id": english_id,
                            "text": english_text,
                            "headword_span": span,
                            "author": english_license["author"],
                            "date_modified": english_modified,
                            "url": _sentence_url(english_id),
                            "license": english_license,
                        },
                        "translation": {
                            "sentence_id": translation_id,
                            "text": translation_text,
                            "author": translation_license["author"],
                            "date_modified": translation_modified,
                            "url": _sentence_url(translation_id),
                            "license": translation_license,
                        },
                        "pair_relation": "PERSIAN_SENTENCE_DIRECTLY_TRANSLATED_FROM_ENGLISH",
                        "status": "NEEDS_BILINGUAL_AND_SENSE_REVIEW",
                    }
                )
        if counts is not None:
            for word, row in counts.items():
                retained = len(selected.get(word, ()))
                valid = row["valid_pairs_before_limit"]
                if retained != min(valid, max_per_headword):
                    raise ValueError("Coverage and candidate counts disagree")
                row["retained_pairs"] = retained
                row["excluded_by_limit"] = valid - retained
        con.close()
    except Exception:
        con.close()
        raise

    candidates = [row for word in sorted(selected) for row in selected[word]]
    return {
        "source": {
            "source_id": "tatoeba",
            "release": source_release,
            "downloads_url": DOWNLOADS_URL,
            "terms_url": TERMS_URL,
            "archive_sha256": pins,
        },
        "language_codes": {
            "english": source_language,
            "translation": translation_language,
        },
        "headword_count": len(headwords),
        "headwords_with_candidates": len(selected),
        "headwords_without_candidates": len(headwords) - len(selected),
        "pairs_examined": pairs_examined,
        "eligible_pairs": eligible_pairs,
        "license_incompatible_pairs": license_mismatch,
        "pairs_missing_required_author_attribution": missing_attribution,
        "cc0_records_absent_from_detailed": cc0_records_absent_from_detailed,
        "ambiguous_or_invalid_headword_occurrences": ambiguous_occurrences,
        "candidate_count": len(candidates),
        "max_per_headword": max_per_headword,
        "candidates": candidates,
        **({"coverage_by_headword": counts} if counts is not None else {}),
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("catalog", "sentences-detailed", "links", "sentences-base", "sentences-cc0"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--source-release", required=True)
    parser.add_argument("--source-language", default="eng")
    parser.add_argument("--translation-language", required=True)
    parser.add_argument("--max-per-headword", type=int, default=5)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = extract_candidates(
            args.catalog,
            args.catalog_sha256,
            args.sentences_detailed,
            args.sentences_detailed_sha256,
            args.links,
            args.links_sha256,
            args.sentences_base,
            args.sentences_base_sha256,
            args.sentences_cc0,
            args.sentences_cc0_sha256,
            args.source_release,
            args.source_language,
            args.translation_language,
            args.max_per_headword,
        )
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(_json_bytes(result))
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
            f"Tatoeba candidate extraction failed ({type(exc).__name__}){detail}; check inputs.\n"
        )
        return 1
    print(
        f"Tatoeba candidates: {result['candidate_count']} pairs for "
        f"{result['headwords_with_candidates']} headwords; "
        f"{result['cc0_records_absent_from_detailed']} unmatched CC0 records excluded; "
        "review required."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
