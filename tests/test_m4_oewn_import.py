"""Synthetic tests for the private OEWN lexical importer."""

import hashlib
import json
import os
import sqlite3
import stat
import zipfile
from pathlib import Path

import pytest

from english_exam import m4_oewn_import as importer


def _fixture(tmp_path: Path, *, dangling: bool = False, pos_mismatch: bool = False):
    entries = {
        "bank": {
            "n": {
                "sense": [
                    {
                        "id": "bank%1:14:00::",
                        "synset": "00000001-n",
                        "antonym": ["missing%1:17:00::" if dangling else "shore%1:17:00::"],
                        "subcat": ["transitive"],
                    }
                ],
                "form": ["banks"],
                "pronunciation": [
                    {"value": "bæŋk", "variety": "US"},
                    {"value": "bæŋk", "variety": "UK"},
                ],
                "custom_field": {"kept": True},
            },
            "v": {
                "sense": [
                    {
                        "id": "bank%2:35:00::",
                        "synset": "00000003-v",
                        "derivation": ["bank%1:14:00::"],
                    }
                ]
            },
        },
        "shore": {"n": {"sense": [{"id": "shore%1:17:00::", "synset": "00000002-n"}]}},
        "bow": {
            "n-1": {"sense": [{"id": "bow%1:06:00::", "synset": "00000004-n"}]},
            "n-2": {"sense": [{"id": "bow%1:06:01::", "synset": "00000005-n"}]},
        },
        "happy": {"s": {"sense": [{"id": "happy%5:00:00:good:01", "synset": "00000006-s"}]}},
    }
    synsets = {
        "00000001-n": {
            "partOfSpeech": "v" if pos_mismatch else "n",
            "definition": ["a financial institution"],
            "members": ["bank"],
            "hypernym": ["00000002-n"],
            "example": ["I went to the bank."],
            "wikidata": ["Q123"],
        },
        "00000002-n": {
            "partOfSpeech": "n",
            "definition": ["land beside water"],
            "members": ["shore"],
            "example": [{"text": "The shore was quiet."}],
        },
        "00000003-v": {
            "partOfSpeech": "v",
            "definition": ["to rely on"],
            "members": ["bank"],
        },
        "00000004-n": {
            "partOfSpeech": "n",
            "definition": ["a curved piece"],
            "members": ["bow"],
        },
        "00000005-n": {
            "partOfSpeech": "n",
            "definition": ["a knot"],
            "members": ["bow"],
        },
        "00000006-s": {
            "partOfSpeech": "s",
            "definition": ["good"],
            "members": ["happy"],
        },
    }
    archive_path = tmp_path / "synthetic-oewn.zip"
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for filename in sorted(importer.ENTRY_FILES):
            payload = entries if filename == "entries-a.json" else {}
            archive.writestr(filename, json.dumps(payload, ensure_ascii=False))
        for filename in sorted(importer.SYNSET_FILES):
            payload = synsets if filename == "noun.animal.json" else {}
            archive.writestr(filename, json.dumps(payload, ensure_ascii=False))
        archive.writestr("frames.json", json.dumps(["frame text"], ensure_ascii=False))
    oewn_license = tmp_path / "LICENSE.md"
    princeton_license = tmp_path / "WNDB_License.txt"
    oewn_license.write_text("OEWN CC BY 4.0 notice", encoding="utf-8")
    princeton_license.write_text("Princeton WordNet notice", encoding="utf-8")
    expected = {
        "lemmas": 4,
        "lexical_entries": 6,
        "senses": 6,
        "synsets": 6,
        "entries_with_forms": 1,
        "entries_with_pronunciation": 1,
        "pronunciation_items": 2,
        "pos_counts": {"n": 2, "v": 1, "n-1": 1, "n-2": 1, "s": 1},
        "sense_relation_counts": {"antonym": 1, "derivation": 1},
        "synset_relation_counts": {"hypernym": 1},
        "json_members": 73,
        "entry_files": 27,
        "synset_files": 45,
    }
    return archive_path, oewn_license, princeton_license, expected


def _import(tmp_path, fixture, *, expected_counts=None):
    archive, oewn_license, princeton_license, counts = fixture
    os.chmod(tmp_path, 0o700)
    output = tmp_path / "oewn.sqlite3"
    manifest = importer.import_archive(
        archive,
        output,
        oewn_license,
        princeton_license,
        expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
        expected_counts=counts if expected_counts is None else expected_counts,
    )
    return output, manifest


def test_import_preserves_entry_identity_relations_and_raw_fields(tmp_path):
    fixture = _fixture(tmp_path)
    output, manifest = _import(tmp_path, fixture)

    assert manifest["counts"]["lemmas"] == 4
    assert manifest["counts"]["lexical_entries"] == 6
    assert manifest["counts"]["senses"] == 6
    assert manifest["counts"]["synsets"] == 6
    assert stat.S_IMODE(output.stat().st_mode) == 0o600

    with sqlite3.connect(output) as con:
        bow_entries = con.execute(
            "SELECT source_pos, normalized_pos FROM lexical_entry "
            "WHERE lemma='bow' ORDER BY source_pos"
        ).fetchall()
        assert bow_entries == [("n-1", "noun"), ("n-2", "noun")]

        bank_entries = con.execute(
            "SELECT source_pos, entry_id FROM lexical_entry "
            "WHERE lemma='bank' ORDER BY source_pos"
        ).fetchall()
        assert len(bank_entries) == 2
        assert bank_entries[0][1] != bank_entries[1][1]

        assert con.execute(
            "SELECT relation, target_sense_id FROM sense_relation "
            "WHERE source_sense_id='bank%1:14:00::'"
        ).fetchall() == [("antonym", "shore%1:17:00::")]
        assert con.execute(
            "SELECT relation, target_synset_id FROM synset_relation "
            "WHERE source_synset_id='00000001-n'"
        ).fetchall() == [("hypernym", "00000002-n")]

        raw_entry = json.loads(
            con.execute(
                "SELECT raw_json FROM lexical_entry WHERE lemma='bank' AND source_pos='n'"
            ).fetchone()[0]
        )
        assert raw_entry["custom_field"] == {"kept": True}
        raw_example = con.execute(
            "SELECT raw_json FROM synset_example WHERE synset_id='00000002-n'"
        ).fetchone()[0]
        assert json.loads(raw_example) == {"text": "The shore was quiet."}

        satellite = con.execute(
            "SELECT source_pos, normalized_pos, is_satellite FROM lexical_entry "
            "WHERE lemma='happy'"
        ).fetchone()
        assert satellite == ("s", "adjective", 1)

        assert con.execute("SELECT COUNT(*) FROM license_notice").fetchone()[0] == 2
        assert con.execute("SELECT COUNT(*) FROM archive_member").fetchone()[0] == 73
        assert json.loads(
            con.execute("SELECT raw_json FROM source_asset WHERE asset_name='frames.json'").fetchone()[0]
        ) == ["frame text"]


def test_rejects_wrong_archive_digest_before_creating_output(tmp_path):
    fixture = _fixture(tmp_path)
    archive, oewn_license, princeton_license, _ = fixture
    output = tmp_path / "must-not-exist.sqlite3"
    os.chmod(tmp_path, 0o700)

    with pytest.raises(ValueError, match="SHA-256"):
        importer.import_archive(
            archive,
            output,
            oewn_license,
            princeton_license,
            expected_sha256="0" * 64,
            expected_counts=None,
        )
    assert not output.exists()


def test_rejects_dangling_sense_relation_and_removes_partial_database(tmp_path):
    fixture = _fixture(tmp_path, dangling=True)
    os.chmod(tmp_path, 0o700)
    output = tmp_path / "failed.sqlite3"
    archive, oewn_license, princeton_license, _ = fixture

    with pytest.raises(sqlite3.IntegrityError):
        importer.import_archive(
            archive,
            output,
            oewn_license,
            princeton_license,
            expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            expected_counts=None,
        )
    assert not output.exists()


def test_rejects_sense_synset_pos_mismatch(tmp_path):
    fixture = _fixture(tmp_path, pos_mismatch=True)
    os.chmod(tmp_path, 0o700)
    output = tmp_path / "failed.sqlite3"
    archive, oewn_license, princeton_license, _ = fixture

    with pytest.raises(ValueError, match="POS mismatch"):
        importer.import_archive(
            archive,
            output,
            oewn_license,
            princeton_license,
            expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            expected_counts=None,
        )
    assert not output.exists()


def test_rejects_unexpected_archive_member(tmp_path):
    fixture = _fixture(tmp_path)
    archive, _, _, _ = fixture
    with zipfile.ZipFile(archive, "a") as zipped:
        zipped.writestr("unexpected.json", "{}")
    os.chmod(tmp_path, 0o700)
    with pytest.raises(ValueError, match="inventory"):
        _import(tmp_path, fixture)
    assert not (tmp_path / "oewn.sqlite3").exists()


def test_refuses_to_overwrite_existing_artifact(tmp_path):
    fixture = _fixture(tmp_path)
    archive, oewn_license, princeton_license, _ = fixture
    output = tmp_path / "existing.sqlite3"
    output.write_bytes(b"keep")
    os.chmod(tmp_path, 0o700)

    with pytest.raises(FileExistsError):
        importer.import_archive(
            archive,
            output,
            oewn_license,
            princeton_license,
            expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            expected_counts=None,
        )
    assert output.read_bytes() == b"keep"


def test_rejects_non_private_output_directory(tmp_path):
    fixture = _fixture(tmp_path)
    archive, oewn_license, princeton_license, _ = fixture
    os.chmod(tmp_path, 0o755)

    with pytest.raises(ValueError, match="private"):
        importer.import_archive(
            archive,
            tmp_path / "oewn.sqlite3",
            oewn_license,
            princeton_license,
            expected_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
            expected_counts=None,
        )


def _replace_zip_member(archive_path: Path, filename: str, replacement: bytes) -> None:
    with zipfile.ZipFile(archive_path) as source:
        members = {
            name: source.read(name)
            for name in source.namelist()
            if name != filename
        }
    with zipfile.ZipFile(archive_path, "w", compression=zipfile.ZIP_DEFLATED) as target:
        for name, content in members.items():
            target.writestr(name, content)
        target.writestr(filename, replacement)


def test_rejects_duplicate_json_object_keys(tmp_path):
    fixture = _fixture(tmp_path)
    archive, _, _, _ = fixture
    duplicate_json = b'{"bank":{"n":{"sense":[]},"n":{"sense":[]}}}'
    _replace_zip_member(archive, "entries-a.json", duplicate_json)
    os.chmod(tmp_path, 0o700)

    with pytest.raises(ValueError, match="Duplicate JSON object key"):
        _import(tmp_path, fixture)
    assert not (tmp_path / "oewn.sqlite3").exists()


def test_rejects_unknown_source_pos(tmp_path):
    fixture = _fixture(tmp_path)
    archive, _, _, _ = fixture
    with zipfile.ZipFile(archive) as zipped:
        entries = json.loads(zipped.read("entries-a.json"))
    entries["bank"]["x"] = entries["bank"].pop("n")
    _replace_zip_member(
        archive,
        "entries-a.json",
        json.dumps(entries, ensure_ascii=False).encode("utf-8"),
    )
    os.chmod(tmp_path, 0o700)

    with pytest.raises(ValueError, match="Unknown OEWN lexical-entry POS"):
        _import(tmp_path, fixture)
    assert not (tmp_path / "oewn.sqlite3").exists()


def test_rejects_unreferenced_synset(tmp_path):
    fixture = _fixture(tmp_path)
    archive, _, _, _ = fixture
    with zipfile.ZipFile(archive) as zipped:
        synsets = json.loads(zipped.read("noun.animal.json"))
    synsets["00000007-n"] = {
        "partOfSpeech": "n",
        "definition": ["not referenced"],
        "members": ["bank"],
    }
    _replace_zip_member(
        archive,
        "noun.animal.json",
        json.dumps(synsets, ensure_ascii=False).encode("utf-8"),
    )
    os.chmod(tmp_path, 0o700)

    with pytest.raises(ValueError, match="Unreferenced Synsets"):
        _import(tmp_path, fixture, expected_counts={})
    assert not (tmp_path / "oewn.sqlite3").exists()


def test_rejects_dangling_synset_relation(tmp_path):
    fixture = _fixture(tmp_path)
    archive, _, _, _ = fixture
    with zipfile.ZipFile(archive) as zipped:
        synsets = json.loads(zipped.read("noun.animal.json"))
    synsets["00000001-n"]["hypernym"] = ["missing-synset"]
    _replace_zip_member(
        archive,
        "noun.animal.json",
        json.dumps(synsets, ensure_ascii=False).encode("utf-8"),
    )
    os.chmod(tmp_path, 0o700)

    with pytest.raises(sqlite3.IntegrityError):
        _import(tmp_path, fixture, expected_counts={})
    assert not (tmp_path / "oewn.sqlite3").exists()
