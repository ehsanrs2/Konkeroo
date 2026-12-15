import csv
import hashlib
import io
import stat
import tarfile

import pytest

from english_exam.m4_tatoeba_candidates import _rows, extract_candidates, main
from english_exam.m4_tatoeba_lesson_evidence import build, lesson_targets, locate_archive
from english_exam.m4_unit_lexical_profile import _json_bytes


def _archive(path, rows):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream, delimiter="\t", lineterminator="\n")
    writer.writerows(rows)
    payload = stream.getvalue().encode("utf-8")
    with tarfile.open(path, "w:bz2") as archive:
        info = tarfile.TarInfo("data.csv")
        info.size = len(payload)
        archive.addfile(info, io.BytesIO(payload))
    return hashlib.sha256(path.read_bytes()).hexdigest()


@pytest.fixture
def inputs(tmp_path):
    catalog = {
        "version": "supplemental-sense-catalog-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "scope": "PRIVATE_AUTHORING_ONLY",
        "snapshot_sha256": "exam-snapshot",
        "sense_count": 3,
        "senses": [
            {"sense_id": "rebuild-verb", "headword": "rebuild", "pos": "Verb"},
            {"sense_id": "readable-adj", "headword": "readable", "pos": "Adjective"},
            {"sense_id": "repaint-verb", "headword": "repaint", "pos": "Verb"},
        ],
    }
    catalog_path = tmp_path / "catalog.json"
    catalog_path.write_bytes(_json_bytes(catalog))
    catalog_pin = hashlib.sha256(catalog_path.read_bytes()).hexdigest()

    detailed_rows = [
        ["1", "eng", "  They rebuild the old bridge today.  ", "alice", "2020-01-01", "2024-01-01"],
        [
            "2",
            "pes",
            "  آنها پل قدیمی را امروز بازسازی می‌کنند.  ",
            "bob",
            "2020-01-02",
            "2024-01-02",
        ],
        ["3", "eng", "The readable label is on the package.", "carol", "2020-01-03", "2024-01-03"],
        ["4", "pes", "برچسب خوانا روی بسته است.", "dave", "2020-01-04", "2024-01-04"],
        [
            "5",
            "eng",
            "They repaint the wall every year.",
            r"\N",
            "2020-01-05",
            "2024-01-05",
        ],
        [
            "6",
            "pes",
            "آنها هر سال دیوار را رنگ‌آمیزی می‌کنند.",
            "frank",
            "2020-01-06",
            "2024-01-06",
        ],
        ["7", "eng", "They rework the old design carefully.", "erin", "2020-01-07", "2024-01-07"],
        [
            "8",
            "pes",
            "آنها طرح قدیمی را با دقت دوباره کار می‌کنند.",
            "george",
            "2020-01-08",
            "2024-01-08",
        ],
        [
            "9",
            "eng",
            "We rebuild and rebuild the bridge today.",
            "hannah",
            "2020-01-09",
            "2024-01-09",
        ],
        ["10", "pes", "ما امروز پل را دوباره بازسازی می‌کنیم.", "ian", "2020-01-10", "2024-01-10"],
        ["11", "eng", "Rebuild it now.", "john", "2020-01-11", "2024-01-11"],
        ["12", "pes", "همین حالا آن را بازسازی کن.", "kyle", "2020-01-12", "2024-01-12"],
        ["13", "fra", "Ignore this French sentence.", "luc", "2020-01-13", "2024-01-13"],
    ]
    base_rows = [
        [str(sentence_id), str(base_id)]
        for sentence_id, base_id in (
            (1, 0),
            (2, 1),
            (3, 0),
            (4, 3),
            (5, 0),
            (6, 5),
            (7, 0),
            (8, 7),
            (9, 0),
            (10, 9),
            (11, 0),
            (12, 11),
        )
    ]
    link_rows = []
    for english_id, translation_id in ((1, 2), (3, 4), (5, 6), (7, 8), (9, 10), (11, 12)):
        link_rows.extend(
            [[str(english_id), str(translation_id)], [str(translation_id), str(english_id)]]
        )
    link_rows.append(["1", "2"])
    cc0_rows = [
        ["3", "eng", "The readable label is on the package.", "2024-01-03"],
        ["8", "pes", "آنها طرح قدیمی را با دقت دوباره کار می‌کنند.", "2024-01-08"],
    ]
    paths = {name: tmp_path / f"{name}.tar.bz2" for name in ("detailed", "links", "base", "cc0")}
    pins = {
        "detailed": _archive(paths["detailed"], detailed_rows),
        "links": _archive(paths["links"], link_rows),
        "base": _archive(paths["base"], base_rows),
        "cc0": _archive(paths["cc0"], cc0_rows),
    }
    return catalog_path, catalog_pin, paths, pins


def _run(inputs, **overrides):
    catalog, catalog_pin, paths, pins = inputs
    args = {
        "catalog_path": catalog,
        "catalog_pin": catalog_pin,
        "detailed_path": paths["detailed"],
        "detailed_pin": pins["detailed"],
        "links_path": paths["links"],
        "links_pin": pins["links"],
        "base_path": paths["base"],
        "base_pin": pins["base"],
        "cc0_path": paths["cc0"],
        "cc0_pin": pins["cc0"],
        "source_release": "synthetic-2026-12-08",
        "source_language": "eng",
        "translation_language": "pes",
        "max_per_headword": 5,
    }
    args.update(overrides)
    return extract_candidates(**args)


def test_direct_translation_pairs_keep_license_and_author_provenance(inputs):
    result = _run(inputs)
    assert result["pairs_examined"] == 6
    assert result["eligible_pairs"] == 4
    assert result["license_incompatible_pairs"] == 1
    assert result["pairs_missing_required_author_attribution"] == 1
    assert result["cc0_records_absent_from_detailed"] == 0
    assert result["ambiguous_or_invalid_headword_occurrences"] == 2
    assert result["candidate_count"] == 2
    assert result["headwords_with_candidates"] == 2
    assert result["headwords_without_candidates"] == 1
    rows = {row["headword"]: row for row in result["candidates"]}
    assert set(rows) == {"rebuild", "readable"}
    rebuild = rows["rebuild"]
    assert rebuild["candidate_sense_ids"] == ["rebuild-verb"]
    assert rebuild["english"]["author"] == "alice"
    assert rebuild["english"]["text"] == "  They rebuild the old bridge today.  "
    start, end = rebuild["english"]["headword_span"]
    assert rebuild["english"]["text"][start:end] == "rebuild"
    assert rebuild["translation"]["text"] == "  آنها پل قدیمی را امروز بازسازی می‌کنند.  "
    assert rebuild["english"]["license"]["id"] == "CC BY 2.0 FR"
    assert rebuild["english"]["license"]["attribution_required"] is True
    assert rebuild["translation"]["author"] == "bob"
    assert rebuild["translation"]["url"].endswith("/2")
    readable = rows["readable"]
    assert readable["english"]["license"]["id"] == "CC0 1.0"
    assert readable["english"]["license"]["attribution_required"] is False
    assert readable["translation"]["license"]["id"] == "CC BY 2.0 FR"
    assert readable["translation"]["author"] == "dave"
    assert result["status"] == "CANDIDATE_NEEDS_SEMANTIC_REVIEW"
    assert result == _run(inputs)


@pytest.mark.parametrize("sentence_id", ["1", "2"])
def test_null_username_marker_rejects_cc_by_pair(inputs, sentence_id):
    _, _, paths, _ = inputs
    rows = list(_rows(paths["detailed"], 6))
    row = next(row for row in rows if row[0] == sentence_id)
    row[3] = r"\N"
    bad_path = paths["detailed"].with_name(f"null-author-{sentence_id}.tar.bz2")
    bad_pin = _archive(bad_path, rows)

    result = _run(inputs, detailed_path=bad_path, detailed_pin=bad_pin)
    assert result["pairs_missing_required_author_attribution"] == 2
    assert result["candidate_count"] == 1
    assert all(row["headword"] != "rebuild" for row in result["candidates"])


def test_null_username_marker_is_normalized_for_cc0(inputs):
    _, _, paths, _ = inputs
    rows = list(_rows(paths["detailed"], 6))
    row = next(row for row in rows if row[0] == "3")
    row[3] = r"\N"
    cc0_author = paths["detailed"].with_name("cc0-null-author.tar.bz2")
    cc0_author_pin = _archive(cc0_author, rows)

    result = _run(inputs, detailed_path=cc0_author, detailed_pin=cc0_author_pin)
    readable = next(row for row in result["candidates"] if row["headword"] == "readable")
    assert readable["english"]["author"] is None
    assert readable["english"]["license"]["author"] is None
    assert result["pairs_missing_required_author_attribution"] == 1


def test_whitespace_only_detailed_sentence_fails_with_row_context(inputs):
    _, _, paths, _ = inputs
    rows = list(_rows(paths["detailed"], 6))
    rows[0][2] = "   "
    bad_path = paths["detailed"].with_name("blank-sentence.tar.bz2")
    bad_pin = _archive(bad_path, rows)
    with pytest.raises(ValueError, match="Empty Tatoeba sentence text at detailed row 1"):
        _run(inputs, detailed_path=bad_path, detailed_pin=bad_pin)


def test_missing_base_and_cc0_mismatch_are_not_silently_accepted(inputs):
    _, _, paths, _ = inputs
    rows = [
        ["1", "0"],
        ["2", "1"],
        ["3", "0"],
        ["4", "3"],
        ["5", "0"],
        ["6", "5"],
        ["7", "0"],
        ["8", "7"],
        ["9", "0"],
        ["10", "9"],
        ["11", "0"],
    ]
    bad_base = paths["base"].with_name("missing-base.tar.bz2")
    bad_base_pin = _archive(bad_base, rows)
    with pytest.raises(ValueError, match="Missing Tatoeba base"):
        _run(inputs, base_path=bad_base, base_pin=bad_base_pin)

    bad_cc0 = paths["cc0"].with_name("bad-cc0.tar.bz2")
    bad_cc0_pin = _archive(
        bad_cc0,
        [["3", "eng", "changed sentence", "2024-01-03"]],
    )
    with pytest.raises(
        ValueError,
        match=r"CC0 text mismatch with detailed export at CC0 row 1, sentence 3",
    ):
        _run(inputs, cc0_path=bad_cc0, cc0_pin=bad_cc0_pin)

    missing_cc0 = paths["cc0"].with_name("missing-cc0-sentence.tar.bz2")
    cc0_rows = list(_rows(paths["cc0"], 4))
    cc0_rows.append(["999", "eng", "They rebuild the old bridge today.", "2024-01-03"])
    missing_cc0_pin = _archive(missing_cc0, cc0_rows)
    result = _run(inputs, cc0_path=missing_cc0, cc0_pin=missing_cc0_pin)
    assert result["cc0_records_absent_from_detailed"] == 1
    assert result["candidate_count"] == 2
    readable = next(row for row in result["candidates"] if row["headword"] == "readable")
    assert readable["english"]["license"]["id"] == "CC0 1.0"
    assert all(row["english"]["sentence_id"] != 999 for row in result["candidates"])

    wrong_language_cc0 = paths["cc0"].with_name("wrong-language-cc0.tar.bz2")
    wrong_language_cc0_pin = _archive(
        wrong_language_cc0,
        [["3", "pes", "The readable label is on the package.", "2024-01-03"]],
    )
    with pytest.raises(
        ValueError,
        match=r"CC0 language mismatch with detailed export at CC0 row 1, sentence 3",
    ):
        _run(inputs, cc0_path=wrong_language_cc0, cc0_pin=wrong_language_cc0_pin)


def test_archive_digest_catalog_and_limits_are_pinned(inputs):
    with pytest.raises(ValueError, match="digest"):
        _run(inputs, detailed_pin="0" * 64)
    with pytest.raises(ValueError, match="digest"):
        _run(inputs, catalog_pin="0" * 64)
    with pytest.raises(ValueError, match="language"):
        _run(inputs, translation_language="Persian")
    with pytest.raises(ValueError, match="limit"):
        _run(inputs, max_per_headword=51)


def test_cli_is_deterministic_private_and_exclusive(inputs, tmp_path, capsys):
    catalog, catalog_pin, paths, pins = inputs
    argv = [
        "--catalog",
        str(catalog),
        "--catalog-sha256",
        catalog_pin,
        "--sentences-detailed",
        str(paths["detailed"]),
        "--sentences-detailed-sha256",
        pins["detailed"],
        "--links",
        str(paths["links"]),
        "--links-sha256",
        pins["links"],
        "--sentences-base",
        str(paths["base"]),
        "--sentences-base-sha256",
        pins["base"],
        "--sentences-cc0",
        str(paths["cc0"]),
        "--sentences-cc0-sha256",
        pins["cc0"],
        "--source-release",
        "synthetic-2026-12-08",
        "--translation-language",
        "pes",
    ]
    first, second = tmp_path / "first.json", tmp_path / "second.json"
    assert main([*argv, "--output", str(first)]) == 0
    assert main([*argv, "--output", str(second)]) == 0
    assert first.read_bytes() == second.read_bytes()
    assert stat.S_IMODE(first.stat().st_mode) == 0o600
    assert main([*argv, "--output", str(first)]) == 1
    captured = capsys.readouterr()
    assert "rebuild" not in captured.out
    assert str(tmp_path) not in captured.err


def test_archive_requires_single_tsv_member(tmp_path):
    path = tmp_path / "two-files.tar.bz2"
    with tarfile.open(path, "w:bz2") as archive:
        for name in ("a.csv", "b.csv"):
            payload = b"1\teng\ttext\tuser\tdate\tdate\n"
            info = tarfile.TarInfo(name)
            info.size = len(payload)
            archive.addfile(info, io.BytesIO(payload))
    with pytest.raises(ValueError, match="one TSV"):
        list(_rows(path, 6))


def _draft(word, ident, pos="verb"):
    return {
        "headword": word,
        "lesson_id": ident,
        "pos": pos,
        "proposed_oewn_sense_id": None,
        "selected_sense_id": None,
        "status": "AUTHORED_PROVISIONAL_NOT_CATALOG",
    }


def _ledger(*lessons):
    return {
        "version": "oewn-affix-review-ledger-r1",
        "status": "ASSISTANT_PROVISIONAL_NOT_CATALOG",
        "rights_status": "UNVERIFIED",
        "lesson_drafts": list(lessons),
    }


def test_provisional_lesson_evidence_keeps_ids_not_senses(inputs, monkeypatch):
    _, _, paths, pins = inputs
    monkeypatch.setattr(
        "english_exam.m4_tatoeba_lesson_evidence.ARCHIVES",
        {key: ((path.name,), pins[key]) for key, path in paths.items()},
    )
    ledger = _ledger(
        _draft("rebuild", "draft-1"),
        _draft("rebuild", "draft-2", "noun"),
        _draft("readable", "draft-3", "adjective"),
        _draft("unlike", "draft-4", "preposition"),
    )
    result = build(ledger, paths)
    assert result["lesson_count"] == 4
    assert result["headword_count"] == 3
    assert result["headwords_without_pairs"] == ["unlike"]
    assert result["candidate_count"] == 2
    assert result["rights_status"] == "UNVERIFIED"
    assert result["scope"] == "PRIVATE_RESEARCH_NOT_CATALOG"
    assert "catalog_sha256" not in result
    rebuild = next(row for row in result["candidates"] if row["headword"] == "rebuild")
    assert rebuild["candidate_lesson_ids"] == ["draft-1", "draft-2"]
    assert rebuild["selected_lesson_id"] is None
    assert "candidate_sense_ids" not in rebuild
    assert rebuild["english"]["author"] == "alice"
    assert rebuild["translation"]["author"] == "bob"
    assert result["license_incompatible_pairs"] == 1


def test_provisional_targets_reject_approval_and_duplicates():
    lesson = _draft("readable", "draft-1", "adjective")
    assert lesson_targets(_ledger(lesson)) == {"readable": ["draft-1"]}
    with pytest.raises(ValueError, match="Invalid provisional lesson"):
        lesson_targets(_ledger(lesson, lesson))
    with pytest.raises(ValueError, match="Invalid provisional lesson"):
        lesson_targets(_ledger({**lesson, "selected_sense_id": "unreviewed"}))
    with pytest.raises(ValueError, match="Invalid provisional ledger"):
        lesson_targets({**_ledger(lesson), "rights_status": "APPROVED"})


def test_archive_discovery_matches_exact_pin(tmp_path):
    wrong = tmp_path / "sentences_CC0.tar.bz2"
    wrong.write_bytes(b"wrong")
    nested = tmp_path / "original"
    nested.mkdir()
    right = nested / "sentencesCC0.tar.bz2"
    right.write_bytes(b"captured")
    pin = hashlib.sha256(b"captured").hexdigest()
    assert locate_archive(tmp_path, (wrong.name, right.name), pin) == right
    with pytest.raises(ValueError, match="Pinned Tatoeba archive not found"):
        locate_archive(tmp_path, (wrong.name,), pin)


def test_coverage_diagnostics_reconcile_selection(inputs, monkeypatch):
    _, _, paths, pins = inputs
    monkeypatch.setattr(
        "english_exam.m4_tatoeba_lesson_evidence.ARCHIVES",
        {key: ((path.name,), pins[key]) for key, path in paths.items()},
    )
    ledger = _ledger(
        _draft("rebuild", "draft-1"),
        _draft("readable", "draft-2", "adjective"),
        _draft("repaint", "draft-3"),
        _draft("unlike", "draft-4", "preposition"),
        _draft("rework", "draft-5"),
    )
    result = build(ledger, paths, coverage_only=True)
    rows = {row["headword"]: row for row in result["coverage"]}
    assert "candidates" not in result
    assert result["candidate_count"] == 2
    assert rows["rebuild"]["exact_english_sentences"] == 3
    assert rows["rebuild"]["exact_sentences_with_persian_link"] == 3
    assert rows["rebuild"]["direct_pairs"] == 3
    assert rows["rebuild"]["invalid_context_pairs"] == 2
    assert rows["rebuild"]["valid_pairs_before_cap"] == 1
    assert rows["repaint"]["missing_attribution_pairs"] == 1
    assert rows["rework"]["license_incompatible_pairs"] == 1
    assert rows["unlike"]["first_blocking_stage"] == "NO_EXACT_ENGLISH_SENTENCE"
    assert result == build(ledger, paths, coverage_only=True)
    for row in rows.values():
        assert row["direct_pairs"] == (
            row["eligible_pairs"]
            + row["license_incompatible_pairs"]
            + row["missing_attribution_pairs"]
            + row["blank_translation_pairs"]
        )
        assert row["eligible_pairs"] == (
            row["invalid_context_pairs"] + row["valid_pairs_before_cap"]
        )
        assert row["valid_pairs_before_cap"] == row["selected_pairs"] + row["capped_pairs"]


def test_coverage_reverse_links_and_exploratory_forms():
    from english_exam.m4_tatoeba_coverage import CoverageProbe

    probe = CoverageProbe({"repaint": ["draft"]}, [_draft("repaint", "draft")])
    probe.record_sentence(1, "They repaint the walls.")
    probe.record_sentence(2, "They repainted the walls.")
    probe.record_sentence(3, "They repaint and repainted the walls.")
    probe.record_link(1, forward=False)
    probe.record_link(1, forward=False)
    probe.record_link(2, forward=True)
    row = probe.report()[0]
    assert row["exact_english_sentences"] == 2
    assert row["exact_sentences_with_persian_link"] == 1
    assert row["exact_sentences_with_forward_link"] == 0
    assert row["variant_only_english_sentences"] == 1
    assert row["variant_only_sentences_with_persian_link"] == 1
    assert row["first_blocking_stage"] == "REVERSE_LINK_ONLY"


def test_coverage_counts_cap_and_reverse_only_from_archives(inputs, monkeypatch):
    _, _, paths, pins = inputs
    detailed = list(_rows(paths["detailed"], 6))
    detailed.append(["14", "pes", "پل را بازسازی می‌کنند.", "author", "date", "date"])
    pins["detailed"] = _archive(paths["detailed"], detailed)
    base = list(_rows(paths["base"], 2))
    base.append(["14", "1"])
    pins["base"] = _archive(paths["base"], base)
    links = list(_rows(paths["links"], 2))
    links.remove(["3", "4"])
    links.append(["1", "14"])
    pins["links"] = _archive(paths["links"], links)
    monkeypatch.setattr(
        "english_exam.m4_tatoeba_lesson_evidence.ARCHIVES",
        {key: ((path.name,), pins[key]) for key, path in paths.items()},
    )
    monkeypatch.setattr("english_exam.m4_tatoeba_lesson_evidence.LIMIT", 1)
    ledger = _ledger(_draft("rebuild", "draft-1"), _draft("readable", "draft-2", "adjective"))
    result = build(ledger, paths, coverage_only=True)
    rows = {row["headword"]: row for row in result["coverage"]}
    assert rows["rebuild"]["valid_pairs_before_cap"] == 2
    assert rows["rebuild"]["selected_pairs"] == 1
    assert rows["rebuild"]["capped_pairs"] == 1
    assert rows["readable"]["exact_sentences_with_persian_link"] == 1
    assert rows["readable"]["direct_pairs"] == 0
    assert rows["readable"]["first_blocking_stage"] == "REVERSE_LINK_ONLY"
