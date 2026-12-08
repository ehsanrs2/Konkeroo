import json
import stat

import pytest

from english_exam import m4_openjam_504_candidates as importer
from english_exam.m4_unit_lexical_profile import _json_bytes


def _word(index):
    value = index
    suffix = ""
    while True:
        suffix = chr(ord("a") + value % 26) + suffix
        value //= 26
        if value == 0:
            break
    return f"term{suffix}"


def _git_blob(data):
    return importer._git_blob_sha1(data)


@pytest.fixture
def inputs(tmp_path, monkeypatch):
    book_words = []
    words_en = []
    translations = []
    for index in range(504):
        headword = _word(index)
        lesson = index // 12 + 1
        order = index % 12 + 1
        sense_id = f"sense-{index:03d}"
        book_words.append({"english": headword, "group": f"lesson-{lesson}", "order": order})
        words_en.append(
            {
                "id": f"word-{index:03d}",
                "english": headword,
                "frequency_rank": index + 1,
                "level": "B1",
                "source_list": "wordfreq+wordnet",
                "senses": [
                    {
                        "id": sense_id,
                        "part_of_speech": "noun",
                        "sense_order": 1,
                        "definition_en": f"Definition for {headword}.",
                        "example_en": (
                            "They use this term in context today."
                            if index == 0
                            else (
                                f"The {headword} appears, and {headword} matters today."
                                if index == 1
                                else f"The {headword} appears in context today."
                            )
                        ),
                    }
                ],
            }
        )
        translations.append(
            {
                "id": f"translation-{index:03d}",
                "sense_id": sense_id,
                "language_code": "fa",
                "meaning": f"معنی {index}",
                "example": f"جملهٔ نمونهٔ {index}.",
            }
        )
    attribution_doc = (
        "v0.1.0 (planned)\n"
        "Each batch is reviewed by a native speaker before inclusion.\n"
    )
    files = {
        "license": "MIT License\nPermission is hereby granted, free of charge.\n",
        "attribution": "v0.1.0 (planned)\\nEach batch is reviewed by a native speaker before inclusion.\\n",
        "book_meta": _json_bytes(
            {
                "slug": "504-essential",
                "word_count": 504,
                "source_attribution": (
                    "Word list compiled from public study materials "
                    "(shahsuvarli/504-essential-words)."
                ),
            }
        ),
        "book_words": _json_bytes({"version": "1.0", "words": book_words}),
        "words_en": _json_bytes(words_en),
        "translations_fa": _json_bytes(translations),
        "integration": "Translations are not yet human-reviewed.\n",
        "books_readme": "The 504-essential book contains 42 lessons.\n",
        "word_list_readme": "This project is licensed under the MIT License.\n",
    }
    paths = {}
    blobs = {}
    for name, value in files.items():
        path = tmp_path / f"{name}.json"
        data = value if isinstance(value, bytes) else value.encode("utf-8")
        path.write_bytes(data)
        paths[name] = path
        blobs[name] = _git_blob(data)
    monkeypatch.setattr(importer, "PINNED_BLOBS", blobs)
    monkeypatch.setattr(importer, "EXPECTED_SENSES", 504)
    monkeypatch.setattr(importer, "OPENJAM_COMMIT", "a" * 40)
    monkeypatch.setattr(importer, "WORD_LIST_COMMIT", "b" * 40)
    return paths, blobs


def test_pinned_504_import_has_full_candidate_coverage(inputs):
    paths, _ = inputs
    inventory, pack = importer.build_candidates(
        paths, openjam_commit="a" * 40, word_list_commit="b" * 40
    )
    assert len(inventory["headwords"]) == 504
    assert inventory["rights_status"] == "UNVERIFIED"
    assert pack["counts"] == {
        "headwords": 504,
        "lessons": 42,
        "words_per_lesson": 12,
        "senses": 504,
        "senses_with_english_examples": 504,
        "senses_with_persian_meanings": 504,
        "senses_with_persian_examples": 504,
        "english_examples_with_exact_headword_once": 502,
        "english_examples_without_exact_headword": 1,
        "english_examples_with_multiple_exact_headword_occurrences": 1,
    }
    assert pack["status"] == "NEEDS_OWNER_AND_PEDAGOGICAL_REVIEW"
    assert pack["translation_review_status"] == "CONFLICTING_UPSTREAM_DOCUMENTATION"
    assert pack["words"][0]["headword"] == "terma"
    first_status = pack["words"][0]["senses"][0]["english_example_status"]
    second_status = pack["words"][1]["senses"][0]["english_example_status"]
    assert first_status == "NEEDS_FORM_AND_CONTEXT_REVIEW"
    assert second_status == "NEEDS_FORM_AND_CONTEXT_REVIEW"
    assert pack["words"][2]["senses"][0]["english_example_status"] == "EXACT_HEADWORD_ONCE"
    assert pack["words"][-1]["lesson"] == "lesson-42"
    assert pack["source"]["license_declared"] == "MIT"
    assert pack["source"]["book_source_license_file_present"] is False
    assert len(pack["provenance_warnings"]) >= 5
    assert len(pack["source"]["files"]) == 9


def test_source_revision_blob_and_provenance_pins_are_enforced(inputs):
    paths, _ = inputs
    with pytest.raises(ValueError, match="revision"):
        importer.build_candidates(paths, openjam_commit="0" * 40, word_list_commit="b" * 40)
    with pytest.raises(ValueError, match="blob mismatch"):
        importer.build_candidates(
            {**paths, "book_words": paths["words_en"]},
            openjam_commit="a" * 40,
            word_list_commit="b" * 40,
        )
    changed = paths["integration"]
    changed.write_text("Translations have been human reviewed.", encoding="utf-8")
    with pytest.raises(ValueError, match="blob mismatch"):
        importer.build_candidates(paths, openjam_commit="a" * 40, word_list_commit="b" * 40)


def test_invalid_lesson_order_is_rejected(inputs):
    paths, blobs = inputs
    book = json.loads(paths["book_words"].read_bytes())
    book["words"][0]["order"] = 2
    paths["book_words"].write_bytes(_json_bytes(book))
    blobs["book_words"] = _git_blob(paths["book_words"].read_bytes())
    with pytest.raises(ValueError, match="order"):
        importer.build_candidates(
            paths, openjam_commit="a" * 40, word_list_commit="b" * 40
        )


def test_missing_persian_example_is_rejected(inputs):
    paths, blobs = inputs
    translations = json.loads(paths["translations_fa"].read_bytes())
    translations[0]["example"] = ""
    paths["translations_fa"].write_bytes(_json_bytes(translations))
    blobs["translations_fa"] = _git_blob(paths["translations_fa"].read_bytes())
    with pytest.raises(ValueError, match="Incomplete Persian"):
        importer.build_candidates(
            paths, openjam_commit="a" * 40, word_list_commit="b" * 40
        )


def test_private_pair_output_is_exclusive_and_cleans_partial_file(inputs, tmp_path):
    paths, _ = inputs
    inventory, pack = importer.build_candidates(
        paths, openjam_commit="a" * 40, word_list_commit="b" * 40
    )
    headwords = tmp_path / "headwords.json"
    candidates = tmp_path / "candidates.json"
    candidates.write_text("keep", encoding="utf-8")
    with pytest.raises(FileExistsError):
        importer._write_private_pair(headwords, candidates, inventory, pack)
    assert not headwords.exists()
    assert candidates.read_text(encoding="utf-8") == "keep"

    candidates.unlink()
    importer._write_private_pair(headwords, candidates, inventory, pack)
    assert stat.S_IMODE(headwords.stat().st_mode) == 0o600
    assert stat.S_IMODE(candidates.stat().st_mode) == 0o600
    assert json.loads(headwords.read_text())["rights_status"] == "UNVERIFIED"
    assert json.loads(candidates.read_text())["counts"]["headwords"] == 504


def test_cli_emits_two_pinned_private_artifacts(inputs, tmp_path, capsys):
    paths, _ = inputs
    argv = []
    for name in (
        "license",
        "attribution",
        "book_meta",
        "book_words",
        "words_en",
        "translations_fa",
        "integration",
        "books_readme",
        "word_list_readme",
    ):
        flag = name.replace("_", "-")
        argv.extend([f"--{flag}", str(paths[name])])
    headwords = tmp_path / "headwords.json"
    candidates = tmp_path / "candidates.json"
    argv.extend(
        [
            "--openjam-commit",
            "a" * 40,
            "--word-list-commit",
            "b" * 40,
            "--headwords-output",
            str(headwords),
            "--candidates-output",
            str(candidates),
        ]
    )
    assert importer.main(argv) == 0
    output = capsys.readouterr().out
    assert "504 headwords" in output
    assert "headwords_sha256=" in output
    assert "candidates_sha256=" in output
    assert importer.main(argv) == 1
