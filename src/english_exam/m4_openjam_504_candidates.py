"""Build private, pinned candidate data from Openjam's 504 Essential book layer."""

import argparse
import hashlib
import json
import os
import re
import sys
from contextlib import ExitStack
from pathlib import Path

from english_exam.m4_context_bank import TOKEN
from english_exam.m4_unit_lexical_profile import _json_bytes

VERSION = "openjam-504-candidates-v1"
OPENJAM_REPOSITORY = "amirj4m/openjam"
OPENJAM_COMMIT = "e05622665494f18d414190b5f738dc1eb4b414fa"
WORD_LIST_REPOSITORY = "shahsuvarli/504-essential-words"
WORD_LIST_COMMIT = "587cf5f6b16b2729cee47dcec3364a09df81c1ef"
EXPECTED_WORDS = 504
EXPECTED_LESSONS = 42
WORDS_PER_LESSON = 12
EXPECTED_SENSES = 1046
GIT_BLOB_SHA1 = re.compile(r"[0-9a-f]{40}")
UPSTREAM_PATHS = {
    "license": "LICENSE",
    "attribution": "ATTRIBUTION.md",
    "book_meta": "books/504-essential/meta.json",
    "book_words": "books/504-essential/words.json",
    "words_en": "data/json/words_en.json",
    "translations_fa": "data/json/translations_fa.json",
    "integration": "INTEGRATION.md",
    "books_readme": "books/README.md",
    "word_list_readme": "README.md",
}
PINNED_BLOBS = {
    "license": "2955ed0e2a3f4123c9c4154722ba2b0de2538f55",
    "attribution": "3fcb7b4259a5caf5f8d3cff1ab1b4fa48143f4e9",
    "book_meta": "807659da80b33496650d7134bea79827e1a19f5c",
    "book_words": "8384944cefd3b7923f931df7e40a54e32180e697",
    "words_en": "49cea038ea5c208aa9f1fb9b3162560bf301ea2a",
    "translations_fa": "eb662763758d7cee4650c2bc967ecfd2c8be01c4",
    "integration": "9a20bae12579e89561cba03be0fff59feac136ec",
    "books_readme": "61f90b591efd923e13a7367c60785e3d7a37850a",
    "word_list_readme": "7ca33d583e6453cc861dfcf599fd85c18f7c35e0",
}
PROVENANCE_WARNINGS = [
    "The 504 book metadata attributes its headword list to shahsuvarli/504-essential-words.",
    (
        "The upstream word-list repository README declares MIT, but no separate LICENSE file "
        "was present at the pinned commit."
    ),
    "Openjam ATTRIBUTION.md is labeled v0.1.0 (planned) and does not document the 504 book layer.",
    (
        "Openjam ATTRIBUTION.md claims native-speaker review, while INTEGRATION.md says "
        "Persian translations are not yet human-reviewed."
    ),
    (
        "The examples are described as original generated examples; they are not the "
        "504 textbook's original sentences."
    ),
    (
        "All meanings, examples and translations require independent educational and "
        "bilingual review before use."
    ),
]


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _json(data):
    return json.loads(data.decode("utf-8"), object_pairs_hook=_unique_object)


def _git_blob_sha1(data):
    header = f"blob {len(data)}\0".encode("ascii")
    return hashlib.sha1(header + data, usedforsecurity=False).hexdigest()


def _read_pinned(name, path):
    data = path.read_bytes()
    actual = _git_blob_sha1(data)
    expected = PINNED_BLOBS[name]
    if GIT_BLOB_SHA1.fullmatch(expected) is None or actual != expected:
        raise ValueError(f"Upstream blob mismatch: {name}")
    return data, {
        "path": UPSTREAM_PATHS[name],
        "git_blob_sha1": actual,
        "sha256": hashlib.sha256(data).hexdigest(),
        "bytes": len(data),
    }


def _nonempty(value):
    return isinstance(value, str) and bool(value.strip())


def build_candidates(paths, openjam_commit=OPENJAM_COMMIT, word_list_commit=WORD_LIST_COMMIT):
    """Validate the pinned 504 layer and emit unapproved local candidate data."""
    if openjam_commit != OPENJAM_COMMIT or word_list_commit != WORD_LIST_COMMIT:
        raise ValueError("Unsupported upstream source revision")
    required = set(PINNED_BLOBS)
    if set(paths) != required:
        raise ValueError("Incomplete Openjam source file set")
    raw = {}
    manifest = {}
    for name in sorted(required):
        raw[name], manifest[name] = _read_pinned(name, Path(paths[name]))

    license_text = raw["license"].decode("utf-8")
    attribution_text = raw["attribution"].decode("utf-8")
    integration_text = raw["integration"].decode("utf-8")
    books_readme = raw["books_readme"].decode("utf-8")
    word_list_readme = raw["word_list_readme"].decode("utf-8")
    if (
        "MIT License" not in license_text
        or "MIT License" not in word_list_readme
        or "504-essential" not in books_readme
        or "v0.1.0 (planned)" not in attribution_text
        or "native speaker" not in attribution_text
        or "not yet" not in integration_text
        or "human-reviewed" not in integration_text
    ):
        raise ValueError("Upstream license or provenance evidence changed")

    meta = _json(raw["book_meta"])
    book = _json(raw["book_words"])
    words = _json(raw["words_en"])
    translations = _json(raw["translations_fa"])
    if (
        meta.get("slug") != "504-essential"
        or meta.get("word_count") != EXPECTED_WORDS
        or "shahsuvarli/504-essential-words" not in meta.get("source_attribution", "")
        or not isinstance(book, dict)
        or book.get("version") != "1.0"
        or not isinstance(book.get("words"), list)
        or len(book["words"]) != EXPECTED_WORDS
        or not isinstance(words, list)
        or not isinstance(translations, list)
    ):
        raise ValueError("Invalid pinned 504 book metadata or data")

    ordered_words = book["words"]
    headwords = []
    group_counts = {}
    seen_words = set()
    for index, row in enumerate(ordered_words):
        if (
            not isinstance(row, dict)
            or set(row) != {"english", "group", "order"}
            or not isinstance(row["english"], str)
            or row["english"] != row["english"].lower()
            or not _nonempty(row["english"])
            or TOKEN.fullmatch(row["english"]) is None
            or row["english"] in seen_words
            or not isinstance(row["group"], str)
            or not row["group"].startswith("lesson-")
            or type(row["order"]) is not int
            or not 1 <= row["order"] <= WORDS_PER_LESSON
        ):
            raise ValueError("Invalid or duplicate 504 headword row")
        lesson_number = int(row["group"].removeprefix("lesson-"))
        if not 1 <= lesson_number <= EXPECTED_LESSONS:
            raise ValueError("Unexpected 504 lesson number")
        expected_group = f"lesson-{lesson_number}"
        if row["group"] != expected_group:
            raise ValueError("Invalid 504 lesson label")
        group_counts[lesson_number] = group_counts.get(lesson_number, 0) + 1
        seen_words.add(row["english"])
        headwords.append(row["english"])
        if row["order"] != (index % WORDS_PER_LESSON) + 1:
            raise ValueError("504 word order is not contiguous within lessons")
        if lesson_number != (index // WORDS_PER_LESSON) + 1:
            raise ValueError("504 lessons are not in canonical order")
    if (
        len(group_counts) != EXPECTED_LESSONS
        or any(count != WORDS_PER_LESSON for count in group_counts.values())
    ):
        raise ValueError("Expected 42 complete lessons of 12 words")

    words_by_english = {}
    seen_word_ids = set()
    for word in words:
        if not isinstance(word, dict) or not isinstance(word.get("english"), str):
            continue
        if word["english"] in seen_words:
            if word["english"] in words_by_english:
                raise ValueError("Duplicate core word for 504 headword")
            if not _nonempty(word.get("id")) or word["id"] in seen_word_ids:
                raise ValueError("Invalid or duplicate core word ID")
            if not isinstance(word.get("senses"), list) or not word["senses"]:
                raise ValueError("Missing core word senses")
            words_by_english[word["english"]] = word
            seen_word_ids.add(word["id"])
    if set(words_by_english) != seen_words:
        raise ValueError("Not all 504 headwords have core lexical entries")

    selected_senses = {}
    for word in words_by_english.values():
        sense_orders = set()
        for sense in word["senses"]:
            if (
                not isinstance(sense, dict)
                or not _nonempty(sense.get("id"))
                or sense["id"] in selected_senses
                or sense.get("part_of_speech") not in {"noun", "verb", "adjective", "adverb"}
                or type(sense.get("sense_order")) is not int
                or sense["sense_order"] < 1
                or (sense["part_of_speech"], sense["sense_order"]) in sense_orders
                or not _nonempty(sense.get("definition_en"))
                or not _nonempty(sense.get("example_en"))
            ):
                raise ValueError("Invalid or duplicate Openjam sense")
            sense_orders.add((sense["part_of_speech"], sense["sense_order"]))
            selected_senses[sense["id"]] = sense
    if len(selected_senses) != EXPECTED_SENSES:
        raise ValueError("Unexpected pinned 504 sense count")

    translations_by_sense = {}
    seen_translation_ids = set()
    for translation in translations:
        if (
            isinstance(translation, dict)
            and translation.get("language_code") == "fa"
            and translation.get("sense_id") in selected_senses
        ):
            sense_id = translation["sense_id"]
            if sense_id in translations_by_sense:
                raise ValueError("Duplicate Persian translation for 504 sense")
            if (
                not _nonempty(translation.get("id"))
                or translation["id"] in seen_translation_ids
                or not _nonempty(translation.get("meaning"))
                or not _nonempty(translation.get("example"))
            ):
                raise ValueError("Incomplete Persian translation candidate")
            seen_translation_ids.add(translation["id"])
            translations_by_sense[sense_id] = translation
    if set(translations_by_sense) != set(selected_senses):
        raise ValueError("Persian meaning or example missing for a 504 sense")

    candidate_words = []
    exact_example_count = 0
    zero_occurrence_count = 0
    multiple_occurrence_count = 0
    for book_row in ordered_words:
        word = words_by_english[book_row["english"]]
        senses = []
        for sense in sorted(
            word["senses"], key=lambda row: (row["sense_order"], row["part_of_speech"])
        ):
            translation = translations_by_sense[sense["id"]]
            example_tokens = [
                match.group().lower() for match in TOKEN.finditer(sense["example_en"])
            ]
            exact_count = example_tokens.count(book_row["english"])
            exact_example_count += exact_count == 1
            zero_occurrence_count += exact_count == 0
            multiple_occurrence_count += exact_count > 1
            senses.append(
                {
                    "source_sense_id": sense["id"],
                    "source_translation_id": translation["id"],
                    "part_of_speech": sense["part_of_speech"],
                    "sense_order": sense["sense_order"],
                    "definition_en": sense["definition_en"],
                    "example_en": sense["example_en"],
                    "meaning_fa": translation["meaning"],
                    "example_fa": translation["example"],
                    "english_example_target_occurrences": exact_count,
                    "english_example_status": (
                        "EXACT_HEADWORD_ONCE"
                        if exact_count == 1
                        else "NEEDS_FORM_AND_CONTEXT_REVIEW"
                    ),
                }
            )
        candidate_words.append(
            {
                "headword": book_row["english"],
                "lesson": book_row["group"],
                "lesson_order": book_row["order"],
                "source_word_id": word["id"],
                "frequency_rank": word.get("frequency_rank"),
                "level": word.get("level"),
                "source_list": word.get("source_list"),
                "senses": senses,
            }
        )

    inventory = {
        "version": "supplemental-headwords-v1",
        "source_id": "openjam-504-essential",
        "revision": f"openjam@{openjam_commit};word-list@{word_list_commit}",
        "rights_status": "UNVERIFIED",
        "headwords": headwords,
    }
    candidate_pack = {
        "version": VERSION,
        "status": "NEEDS_OWNER_AND_PEDAGOGICAL_REVIEW",
        "scope": "PRIVATE_SOURCE_CANDIDATES_ONLY",
        "rights_status": "UNVERIFIED",
        "translation_review_status": "CONFLICTING_UPSTREAM_DOCUMENTATION",
        "source": {
            "repository": OPENJAM_REPOSITORY,
            "commit": openjam_commit,
            "license_declared": "MIT",
            "license_url": (
                f"https://github.com/{OPENJAM_REPOSITORY}/blob/{openjam_commit}/LICENSE"
            ),
            "book_source_repository": WORD_LIST_REPOSITORY,
            "book_source_commit": word_list_commit,
            "book_source_license_claim": "MIT_DECLARED_IN_README_ONLY",
            "book_source_license_file_present": False,
            "source_attribution": meta["source_attribution"],
            "files": manifest,
        },
        "provenance_warnings": PROVENANCE_WARNINGS,
        "counts": {
            "headwords": len(candidate_words),
            "lessons": len(group_counts),
            "words_per_lesson": WORDS_PER_LESSON,
            "senses": len(selected_senses),
            "senses_with_english_examples": len(selected_senses),
            "senses_with_persian_meanings": len(translations_by_sense),
            "senses_with_persian_examples": len(translations_by_sense),
            "english_examples_with_exact_headword_once": exact_example_count,
            "english_examples_without_exact_headword": zero_occurrence_count,
            "english_examples_with_multiple_exact_headword_occurrences": multiple_occurrence_count,
        },
        "words": candidate_words,
    }
    return inventory, candidate_pack


def _write_private_pair(headwords_path, candidates_path, inventory, candidates):
    headwords_path = Path(headwords_path)
    candidates_path = Path(candidates_path)
    if headwords_path.resolve() == candidates_path.resolve():
        raise ValueError("Output paths must be different")
    created = []
    head_fd = None
    candidates_fd = None
    try:
        head_fd = os.open(headwords_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        created.append(headwords_path)
        candidates_fd = os.open(
            candidates_path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600
        )
        created.append(candidates_path)
        with ExitStack() as stack:
            head_stream = stack.enter_context(os.fdopen(head_fd, "wb"))
            head_fd = None
            candidates_stream = stack.enter_context(os.fdopen(candidates_fd, "wb"))
            candidates_fd = None
            head_stream.write(_json_bytes(inventory))
            candidates_stream.write(_json_bytes(candidates))
    except Exception:
        if head_fd is not None:
            os.close(head_fd)
        if candidates_fd is not None:
            os.close(candidates_fd)
        for output_path in created:
            output_path.unlink(missing_ok=True)
        raise


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in (
        "license",
        "attribution",
        "book-meta",
        "book-words",
        "words-en",
        "translations-fa",
        "integration",
        "books-readme",
        "word-list-readme",
    ):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--openjam-commit", required=True)
    parser.add_argument("--word-list-commit", required=True)
    parser.add_argument("--headwords-output", type=Path, required=True)
    parser.add_argument("--candidates-output", type=Path, required=True)
    args = parser.parse_args(argv)
    paths = {
        "license": args.license,
        "attribution": args.attribution,
        "book_meta": args.book_meta,
        "book_words": args.book_words,
        "words_en": args.words_en,
        "translations_fa": args.translations_fa,
        "integration": args.integration,
        "books_readme": args.books_readme,
        "word_list_readme": args.word_list_readme,
    }
    try:
        inventory, candidates = build_candidates(
            paths, args.openjam_commit, args.word_list_commit
        )
        _write_private_pair(
            args.headwords_output,
            args.candidates_output,
            inventory,
            candidates,
        )
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(
            f"Openjam 504 candidate import failed ({type(exc).__name__}); check inputs.\n"
        )
        return 1
    counts = candidates["counts"]
    headwords_sha = hashlib.sha256(args.headwords_output.read_bytes()).hexdigest()
    candidates_sha = hashlib.sha256(args.candidates_output.read_bytes()).hexdigest()
    print(
        f"Prepared {counts['headwords']} 504 headwords and {counts['senses']} sense candidates; "
        f"rights and pedagogy review required. headwords_sha256={headwords_sha} "
        f"candidates_sha256={candidates_sha}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
