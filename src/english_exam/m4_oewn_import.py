"""Build a private, revision-pinned SQLite sidecar from Open English WordNet 2025."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import stat
import sys
import zipfile
from collections import Counter
from pathlib import Path
from typing import Any

VERSION = "oewn-private-import-v1"
SOURCE_ID = "oewn-core-2025"
RELEASE = "2025-edition"
TAG_COMMIT = "dc343f2683279ecbb13fab4e2fd778d7b162d287"
ARCHIVE_NAME = "english-wordnet-2025-json.zip"
ARCHIVE_URL = (
    "https://github.com/globalwordnet/english-wordnet/releases/download/"
    "2025-edition/english-wordnet-2025-json.zip"
)
EXPECTED_SHA256 = "7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51"
LICENSE_DECLARATION = (
    "OEWN contributions are declared CC BY 4.0; underlying Princeton "
    "WordNet license terms also apply."
)
ATTRIBUTION = "Princeton WordNet; Open English WordNet team. Do not imply Princeton endorsement."

ENTRY_FILES = {
    "entries-0.json",
    *(f"entries-{letter}.json" for letter in "abcdefghijklmnopqrstuvwxyz"),
}
SYNSET_STEMS = (
    "adj.all",
    "adj.pert",
    "adj.ppl",
    "adv.all",
    "noun.act",
    "noun.animal",
    "noun.artifact",
    "noun.attribute",
    "noun.body",
    "noun.cognition",
    "noun.communication",
    "noun.event",
    "noun.feeling",
    "noun.food",
    "noun.group",
    "noun.location",
    "noun.motive",
    "noun.object",
    "noun.person",
    "noun.phenomenon",
    "noun.plant",
    "noun.possession",
    "noun.process",
    "noun.quantity",
    "noun.relation",
    "noun.shape",
    "noun.state",
    "noun.substance",
    "noun.time",
    "noun.Tops",
    "verb.body",
    "verb.change",
    "verb.cognition",
    "verb.communication",
    "verb.competition",
    "verb.consumption",
    "verb.contact",
    "verb.creation",
    "verb.emotion",
    "verb.motion",
    "verb.perception",
    "verb.possession",
    "verb.social",
    "verb.stative",
    "verb.weather",
)
SYNSET_FILES = {f"{stem}.json" for stem in SYNSET_STEMS}
EXPECTED_MEMBERS = ENTRY_FILES | SYNSET_FILES | {"frames.json"}

SOURCE_POS = {
    "n": "noun",
    "n-1": "noun",
    "n-2": "noun",
    "v": "verb",
    "v-1": "verb",
    "v-2": "verb",
    "a": "adjective",
    "a-1": "adjective",
    "a-2": "adjective",
    "s": "adjective",
    "r": "adverb",
}
SYNSET_POS = {"n": "noun", "v": "verb", "a": "adjective", "s": "adjective", "r": "adverb"}
SENSE_RELATIONS = (
    "exemplifies",
    "pertainym",
    "derivation",
    "event",
    "antonym",
    "state",
    "agent",
    "result",
    "body_part",
    "undergoer",
    "also",
    "property",
    "location",
    "by_means_of",
    "instrument",
    "uses",
    "material",
    "vehicle",
    "participle",
    "similar",
    "destination",
)
SYNSET_RELATIONS = (
    "similar",
    "domain_region",
    "domain_topic",
    "entails",
    "mero_substance",
    "also",
    "causes",
    "hypernym",
    "mero_part",
    "mero_member",
    "attribute",
    "exemplifies",
)

EXPECTED_POS_COUNTS = {
    "n": 98137,
    "r": 4489,
    "a": 21619,
    "v": 11595,
    "n-1": 42,
    "n-2": 41,
    "v-1": 11,
    "v-2": 11,
    "a-1": 1,
    "a-2": 1,
    "s": 22,
}
EXPECTED_SENSE_RELATION_COUNTS = {
    "exemplifies": 6625,
    "pertainym": 7372,
    "derivation": 73540,
    "event": 7734,
    "antonym": 7988,
    "state": 502,
    "agent": 2922,
    "result": 1352,
    "body_part": 41,
    "undergoer": 841,
    "also": 1148,
    "property": 312,
    "location": 263,
    "by_means_of": 1192,
    "instrument": 792,
    "uses": 714,
    "material": 113,
    "vehicle": 86,
    "participle": 73,
    "similar": 2,
    "destination": 17,
}
EXPECTED_SYNSET_RELATION_COUNTS = {
    "similar": 23176,
    "domain_region": 2,
    "domain_topic": 6433,
    "entails": 407,
    "mero_substance": 825,
    "also": 2950,
    "causes": 221,
    "hypernym": 88075,
    "mero_part": 5387,
    "mero_member": 723,
    "attribute": 1260,
    "exemplifies": 1639,
}
EXPECTED_COUNTS = {
    "lemmas": 128009,
    "lexical_entries": 135969,
    "senses": 185129,
    "synsets": 107519,
    "entries_with_forms": 3084,
    "entries_with_pronunciation": 32473,
    "pronunciation_items": 43534,
    "pos_counts": EXPECTED_POS_COUNTS,
    "sense_relation_counts": EXPECTED_SENSE_RELATION_COUNTS,
    "synset_relation_counts": EXPECTED_SYNSET_RELATION_COUNTS,
    "json_members": 73,
    "entry_files": 27,
    "synset_files": 45,
}


SCHEMA = """
PRAGMA foreign_keys = ON;
PRAGMA user_version = 1;
CREATE TABLE source_manifest (
    source_id TEXT PRIMARY KEY,
    release_tag TEXT NOT NULL,
    tag_commit TEXT NOT NULL,
    archive_name TEXT NOT NULL,
    archive_url TEXT NOT NULL,
    archive_sha256 TEXT NOT NULL,
    archive_bytes INTEGER NOT NULL CHECK (archive_bytes > 0),
    importer_version TEXT NOT NULL,
    license_declaration TEXT NOT NULL,
    attribution TEXT NOT NULL,
    manifest_json TEXT NOT NULL
);
CREATE TABLE license_notice (
    filename TEXT PRIMARY KEY,
    sha256 TEXT NOT NULL,
    text TEXT NOT NULL
);
CREATE TABLE archive_member (
    filename TEXT PRIMARY KEY,
    member_kind TEXT NOT NULL,
    uncompressed_bytes INTEGER NOT NULL CHECK (uncompressed_bytes >= 0),
    sha256 TEXT NOT NULL
);
CREATE TABLE source_asset (
    asset_name TEXT PRIMARY KEY,
    raw_json TEXT NOT NULL
);
CREATE TABLE lemma (
    lemma TEXT PRIMARY KEY,
    lookup_key TEXT NOT NULL
);
CREATE INDEX lemma_lookup_idx ON lemma(lookup_key);
CREATE TABLE lexical_entry (
    entry_id TEXT PRIMARY KEY,
    lemma TEXT NOT NULL REFERENCES lemma(lemma),
    source_pos TEXT NOT NULL,
    normalized_pos TEXT NOT NULL,
    is_satellite INTEGER NOT NULL CHECK (is_satellite IN (0, 1)),
    raw_json TEXT NOT NULL,
    UNIQUE (lemma, source_pos)
);
CREATE INDEX lexical_entry_lemma_idx ON lexical_entry(lemma);
CREATE INDEX lexical_entry_pos_idx ON lexical_entry(normalized_pos);
CREATE TABLE lexical_form (
    entry_id TEXT NOT NULL REFERENCES lexical_entry(entry_id),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    form TEXT NOT NULL,
    PRIMARY KEY (entry_id, ordinal)
);
CREATE TABLE pronunciation (
    entry_id TEXT NOT NULL REFERENCES lexical_entry(entry_id),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    value TEXT NOT NULL,
    variety TEXT,
    raw_json TEXT NOT NULL,
    PRIMARY KEY (entry_id, ordinal)
);
CREATE TABLE synset (
    synset_id TEXT PRIMARY KEY,
    source_pos TEXT NOT NULL,
    normalized_pos TEXT NOT NULL,
    raw_json TEXT NOT NULL
);
CREATE TABLE synset_definition (
    synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    definition TEXT NOT NULL,
    PRIMARY KEY (synset_id, ordinal)
);
CREATE TABLE synset_example (
    synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    plain_text TEXT,
    raw_json TEXT NOT NULL,
    PRIMARY KEY (synset_id, ordinal)
);
CREATE TABLE synset_member (
    synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    member TEXT NOT NULL,
    lookup_key TEXT NOT NULL,
    PRIMARY KEY (synset_id, ordinal)
);
CREATE INDEX synset_member_lookup_idx ON synset_member(lookup_key);
CREATE TABLE synset_metadata (
    synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    field_name TEXT NOT NULL,
    value_json TEXT NOT NULL,
    PRIMARY KEY (synset_id, field_name)
);
CREATE TABLE synset_relation (
    source_synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    relation TEXT NOT NULL,
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    target_synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    PRIMARY KEY (source_synset_id, relation, ordinal),
    UNIQUE (source_synset_id, relation, target_synset_id),
    CHECK (source_synset_id <> target_synset_id)
);
CREATE INDEX synset_relation_target_idx ON synset_relation(target_synset_id);
CREATE TABLE sense (
    sense_id TEXT PRIMARY KEY,
    entry_id TEXT NOT NULL REFERENCES lexical_entry(entry_id),
    synset_id TEXT NOT NULL REFERENCES synset(synset_id),
    raw_json TEXT NOT NULL
);
CREATE INDEX sense_entry_idx ON sense(entry_id);
CREATE INDEX sense_synset_idx ON sense(synset_id);
CREATE TABLE sense_relation (
    source_sense_id TEXT NOT NULL REFERENCES sense(sense_id),
    relation TEXT NOT NULL,
    ordinal INTEGER NOT NULL CHECK (ordinal >= 0),
    target_sense_id TEXT NOT NULL REFERENCES sense(sense_id),
    PRIMARY KEY (source_sense_id, relation, ordinal),
    UNIQUE (source_sense_id, relation, target_sense_id),
    CHECK (source_sense_id <> target_sense_id)
);
CREATE INDEX sense_relation_target_idx ON sense_relation(target_sense_id);
"""


def _json_text(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(",", ":"))


def _sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def _sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _entry_id(lemma: str, source_pos: str) -> str:
    payload = _json_text([VERSION, lemma, source_pos]).encode("utf-8")
    return "oewn-entry-v1:" + _sha256_bytes(payload)


def _source_pos(value: Any) -> str:
    if not isinstance(value, str) or value not in SOURCE_POS:
        raise ValueError("Unknown OEWN lexical-entry POS")
    return SOURCE_POS[value]


def _synset_pos(value: Any) -> str:
    if not isinstance(value, str) or value not in SYNSET_POS:
        raise ValueError("Unknown OEWN Synset POS")
    return SYNSET_POS[value]


def _string_list(value: Any, field: str, *, allow_empty: bool = True) -> list[str]:
    if not isinstance(value, list) or (not allow_empty and not value):
        raise ValueError(f"Invalid {field} list")
    if any(not isinstance(item, str) or not item.strip() for item in value):
        raise ValueError(f"Invalid value in {field} list")
    return value


def _relation_targets(
    record: dict[str, Any], relation_names: tuple[str, ...]
) -> list[tuple[str, int, str]]:
    rows = []
    for relation in relation_names:
        if relation not in record:
            continue
        targets = _string_list(record[relation], relation)
        if len(set(targets)) != len(targets):
            raise ValueError(f"Duplicate target in {relation}")
        for ordinal, target in enumerate(targets):
            rows.append((relation, ordinal, target))
    return rows


def _unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON object key: {key}")
        result[key] = value
    return result


def _load_member(
    archive: zipfile.ZipFile, filename: str, *, require_object: bool = True
) -> tuple[Any, bytes]:
    raw = archive.read(filename)
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique_object)
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Invalid UTF-8 JSON member: {filename}") from exc
    if require_object and not isinstance(value, dict):
        raise ValueError(f"Expected JSON object in {filename}")
    return value, raw


def _license(path: Path) -> tuple[str, str]:
    raw = path.resolve(strict=True).read_bytes()
    if not raw:
        raise ValueError("License notice must not be empty")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise ValueError("License notice must be UTF-8 text") from exc
    return _sha256_bytes(raw), text


def _check_private_output(output: Path) -> Path:
    parent = output.parent.resolve(strict=True)
    if stat.S_IMODE(parent.stat().st_mode) & 0o077:
        raise ValueError("Output directory must be private (mode 0700 or stricter)")
    destination = parent / output.name
    if destination.exists() or destination.is_symlink():
        raise FileExistsError("Output already exists; choose a fresh artifact path")
    return destination


def _insert_synsets(
    con: sqlite3.Connection,
    archive: zipfile.ZipFile,
    archive_members: list[tuple[str, str, int, str]],
    synset_relations: list[tuple[str, str, int, str]],
    counters: Counter[str],
) -> None:
    core_fields = {"partOfSpeech", "definition", "example", "members"}
    for filename in sorted(SYNSET_FILES):
        value, raw = _load_member(archive, filename)
        archive_members.append((filename, "synset", len(raw), _sha256_bytes(raw)))
        for synset_id, record in value.items():
            if not isinstance(synset_id, str) or not synset_id or not isinstance(record, dict):
                raise ValueError(f"Invalid Synset record in {filename}")
            source_pos = record.get("partOfSpeech")
            normalized_pos = _synset_pos(source_pos)
            definitions = _string_list(record.get("definition"), "definition", allow_empty=False)
            members = _string_list(record.get("members"), "members", allow_empty=False)
            examples = record.get("example", [])
            if not isinstance(examples, list):
                raise TypeError("Expected Synset examples to be a list")
            if any(not isinstance(item, (str, dict)) for item in examples):
                raise ValueError("Unsupported Synset example structure")
            con.execute(
                "INSERT INTO synset VALUES (?, ?, ?, ?)",
                (synset_id, source_pos, normalized_pos, _json_text(record)),
            )
            counters["synsets"] += 1
            con.executemany(
                "INSERT INTO synset_definition VALUES (?, ?, ?)",
                [(synset_id, index, item) for index, item in enumerate(definitions)],
            )
            con.executemany(
                "INSERT INTO synset_example VALUES (?, ?, ?, ?)",
                [
                    (
                        synset_id,
                        index,
                        item if isinstance(item, str) else None,
                        _json_text(item),
                    )
                    for index, item in enumerate(examples)
                ],
            )
            con.executemany(
                "INSERT INTO synset_member VALUES (?, ?, ?, ?)",
                [(synset_id, index, item, item.casefold()) for index, item in enumerate(members)],
            )
            for relation, ordinal, target in _relation_targets(record, SYNSET_RELATIONS):
                if target == synset_id:
                    raise ValueError(f"Self-referencing Synset relation: {synset_id}")
                synset_relations.append((synset_id, relation, ordinal, target))
                counters[f"synset_relation:{relation}"] += 1
            for field, item in record.items():
                if field not in core_fields and field not in SYNSET_RELATIONS:
                    con.execute(
                        "INSERT INTO synset_metadata VALUES (?, ?, ?)",
                        (synset_id, field, _json_text(item)),
                    )
    counters["synset_files"] = len(SYNSET_FILES)


def _insert_entries(
    con: sqlite3.Connection,
    archive: zipfile.ZipFile,
    archive_members: list[tuple[str, str, int, str]],
    sense_relations: list[tuple[str, str, int, str]],
    counters: Counter[str],
) -> None:
    for filename in sorted(ENTRY_FILES):
        value, raw = _load_member(archive, filename)
        archive_members.append((filename, "lexical_entries", len(raw), _sha256_bytes(raw)))
        for lemma, entries in value.items():
            if not isinstance(lemma, str) or not lemma.strip() or not isinstance(entries, dict):
                raise ValueError(f"Invalid lemma record in {filename}")
            con.execute(
                "INSERT INTO lemma VALUES (?, ?)",
                (lemma, lemma.casefold()),
            )
            counters["lemmas"] += 1
            if not entries:
                raise ValueError(f"Empty lexical-entry map for {lemma}")
            for source_pos, record in entries.items():
                normalized_pos = _source_pos(source_pos)
                if not isinstance(record, dict):
                    raise TypeError(f"Expected lexical entry object: {lemma}/{source_pos}")
                senses = record.get("sense")
                if not isinstance(senses, list) or not senses:
                    raise ValueError(f"Missing lexical senses: {lemma}/{source_pos}")
                entry_id = _entry_id(lemma, source_pos)
                con.execute(
                    "INSERT INTO lexical_entry VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        entry_id,
                        lemma,
                        source_pos,
                        normalized_pos,
                        int(source_pos == "s"),
                        _json_text(record),
                    ),
                )
                counters["lexical_entries"] += 1
                forms = record.get("form", [])
                if not isinstance(forms, list):
                    raise TypeError("Expected lexical forms to be a list")
                if any(not isinstance(item, str) or not item.strip() for item in forms):
                    raise ValueError("Invalid lexical form")
                if forms:
                    counters["entries_with_forms"] += 1
                con.executemany(
                    "INSERT INTO lexical_form VALUES (?, ?, ?)",
                    [(entry_id, index, item) for index, item in enumerate(forms)],
                )
                pronunciations = record.get("pronunciation", [])
                if not isinstance(pronunciations, list):
                    raise TypeError("Expected pronunciations to be a list")
                if pronunciations:
                    counters["entries_with_pronunciation"] += 1
                for index, item in enumerate(pronunciations):
                    if not isinstance(item, dict) or not isinstance(item.get("value"), str):
                        raise TypeError("Expected pronunciation records with string values")
                    variety = item.get("variety")
                    if variety is not None and not isinstance(variety, str):
                        raise ValueError("Invalid pronunciation variety")
                    con.execute(
                        "INSERT INTO pronunciation VALUES (?, ?, ?, ?, ?)",
                        (entry_id, index, item["value"], variety, _json_text(item)),
                    )
                    counters["pronunciation_items"] += 1
                seen_entry_senses: set[str] = set()
                for sense_record in senses:
                    if not isinstance(sense_record, dict):
                        raise TypeError("Expected lexical Sense records to be objects")
                    sense_id = sense_record.get("id")
                    synset_id = sense_record.get("synset")
                    if (
                        not isinstance(sense_id, str)
                        or not sense_id
                        or not isinstance(synset_id, str)
                        or not synset_id
                        or sense_id in seen_entry_senses
                    ):
                        raise ValueError("Invalid or repeated lexical Sense identity")
                    seen_entry_senses.add(sense_id)
                    con.execute(
                        "INSERT INTO sense VALUES (?, ?, ?, ?)",
                        (sense_id, entry_id, synset_id, _json_text(sense_record)),
                    )
                    counters["senses"] += 1
                    for relation, ordinal, target in _relation_targets(
                        sense_record, SENSE_RELATIONS
                    ):
                        if target == sense_id:
                            raise ValueError(f"Self-referencing Sense relation: {sense_id}")
                        sense_relations.append((sense_id, relation, ordinal, target))
                        counters[f"sense_relation:{relation}"] += 1
    counters["entry_files"] = len(ENTRY_FILES)


def _actual_counts(
    con: sqlite3.Connection,
    counters: Counter[str],
    archive_member_count: int,
) -> dict[str, Any]:
    pos_counts = {
        row[0]: row[1]
        for row in con.execute(
            "SELECT source_pos, COUNT(*) FROM lexical_entry GROUP BY source_pos ORDER BY source_pos"
        )
    }
    sense_relations = {
        row[0]: row[1]
        for row in con.execute(
            "SELECT relation, COUNT(*) FROM sense_relation GROUP BY relation ORDER BY relation"
        )
    }
    synset_relations = {
        row[0]: row[1]
        for row in con.execute(
            "SELECT relation, COUNT(*) FROM synset_relation GROUP BY relation ORDER BY relation"
        )
    }
    multi_pos = con.execute(
        "SELECT COUNT(*) FROM (SELECT lemma FROM lexical_entry GROUP BY lemma HAVING COUNT(*) > 1)"
    ).fetchone()[0]
    return {
        "lemmas": con.execute("SELECT COUNT(*) FROM lemma").fetchone()[0],
        "lexical_entries": con.execute("SELECT COUNT(*) FROM lexical_entry").fetchone()[0],
        "senses": con.execute("SELECT COUNT(*) FROM sense").fetchone()[0],
        "synsets": con.execute("SELECT COUNT(*) FROM synset").fetchone()[0],
        "entries_with_forms": con.execute(
            "SELECT COUNT(DISTINCT entry_id) FROM lexical_form"
        ).fetchone()[0],
        "entries_with_pronunciation": con.execute(
            "SELECT COUNT(DISTINCT entry_id) FROM pronunciation"
        ).fetchone()[0],
        "pronunciation_items": con.execute("SELECT COUNT(*) FROM pronunciation").fetchone()[0],
        "pos_counts": pos_counts,
        "sense_relation_counts": sense_relations,
        "synset_relation_counts": synset_relations,
        "json_members": archive_member_count,
        "entry_files": counters["entry_files"],
        "synset_files": counters["synset_files"],
        "lemmas_with_multiple_source_pos_entries": multi_pos,
        "forms": con.execute("SELECT COUNT(*) FROM lexical_form").fetchone()[0],
        "definitions": con.execute("SELECT COUNT(*) FROM synset_definition").fetchone()[0],
        "examples": con.execute("SELECT COUNT(*) FROM synset_example").fetchone()[0],
        "synset_members": con.execute("SELECT COUNT(*) FROM synset_member").fetchone()[0],
        "sense_relation_edges": con.execute("SELECT COUNT(*) FROM sense_relation").fetchone()[0],
        "synset_relation_edges": con.execute("SELECT COUNT(*) FROM synset_relation").fetchone()[0],
    }


def _validate_database(con: sqlite3.Connection) -> None:
    if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
        raise ValueError("SQLite integrity_check failed")
    if con.execute("PRAGMA foreign_key_check").fetchone() is not None:
        raise ValueError("SQLite foreign_key_check failed")
    mismatch = con.execute(
        """
        SELECT COUNT(*)
        FROM sense se
        JOIN lexical_entry le ON le.entry_id = se.entry_id
        JOIN synset sy ON sy.synset_id = se.synset_id
        WHERE le.normalized_pos <> sy.normalized_pos
        """
    ).fetchone()[0]
    if mismatch:
        raise ValueError("Sense and Synset POS mismatch")
    unreferenced = con.execute(
        """
        SELECT COUNT(*) FROM synset sy
        WHERE NOT EXISTS (SELECT 1 FROM sense se WHERE se.synset_id = sy.synset_id)
        """
    ).fetchone()[0]
    if unreferenced:
        raise ValueError("Unreferenced Synsets found")
    member_mismatch = con.execute(
        """
        SELECT COUNT(*)
        FROM sense se
        JOIN lexical_entry le ON le.entry_id = se.entry_id
        JOIN lemma lm ON lm.lemma = le.lemma
        WHERE NOT EXISTS (
            SELECT 1 FROM synset_member sm
            WHERE sm.synset_id = se.synset_id AND sm.lookup_key = lm.lookup_key
        )
        """
    ).fetchone()[0]
    if member_mismatch:
        raise ValueError("Lexical-entry lemma does not match its Synset members")


def _compare_expected(actual: dict[str, Any], expected: dict[str, Any]) -> None:
    for field, expected_value in expected.items():
        if actual.get(field) != expected_value:
            raise ValueError(
                f"Pinned source count mismatch for {field}: "
                f"expected {expected_value!r}, got {actual.get(field)!r}"
            )


def import_archive(
    archive_path: Path,
    output_path: Path,
    oewn_license_path: Path,
    princeton_license_path: Path,
    *,
    expected_sha256: str = EXPECTED_SHA256,
    expected_counts: dict[str, Any] | None = EXPECTED_COUNTS,
    expected_members: set[str] | None = EXPECTED_MEMBERS,
) -> dict[str, Any]:
    """Import the pinned archive to a fresh private SQLite artifact."""
    archive_path = archive_path.resolve(strict=True)
    oewn_license_path = oewn_license_path.resolve(strict=True)
    princeton_license_path = princeton_license_path.resolve(strict=True)
    archive_sha256 = _sha256_file(archive_path)
    if archive_sha256 != expected_sha256:
        raise ValueError("OEWN archive SHA-256 does not match the pinned release")
    archive_bytes = archive_path.stat().st_size
    oewn_license_sha, oewn_license_text = _license(oewn_license_path)
    princeton_license_sha, princeton_license_text = _license(princeton_license_path)
    destination = _check_private_output(output_path)

    archive_members: list[tuple[str, str, int, str]] = []
    synset_relations: list[tuple[str, str, int, str]] = []
    sense_relations: list[tuple[str, str, int, str]] = []
    counters: Counter[str] = Counter()
    created = False
    try:
        with zipfile.ZipFile(archive_path) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)) or any(name.endswith("/") for name in names):
                raise ValueError("Archive contains duplicate names or directory entries")
            actual_members = set(names)
            if expected_members is not None and actual_members != expected_members:
                missing = sorted(expected_members - actual_members)
                unexpected = sorted(actual_members - expected_members)
                raise ValueError(
                    f"Unexpected OEWN archive inventory; missing={missing}, unexpected={unexpected}"
                )
            if archive.testzip() is not None:
                raise ValueError("OEWN ZIP CRC verification failed")
            if "frames.json" not in actual_members:
                raise ValueError("Missing frames.json")
            frames, frames_raw = _load_member(archive, "frames.json", require_object=False)
            archive_members.append(
                ("frames.json", "frames", len(frames_raw), _sha256_bytes(frames_raw))
            )

            fd = os.open(destination, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            created = True
            os.close(fd)
            con = sqlite3.connect(destination)
            try:
                con.execute("PRAGMA foreign_keys = ON")
                con.execute("PRAGMA journal_mode = DELETE")
                con.execute("PRAGMA synchronous = FULL")
                con.executescript(SCHEMA)
                with con:
                    con.execute(
                        "INSERT INTO license_notice VALUES (?, ?, ?)",
                        (oewn_license_path.name, oewn_license_sha, oewn_license_text),
                    )
                    con.execute(
                        "INSERT INTO license_notice VALUES (?, ?, ?)",
                        (
                            princeton_license_path.name,
                            princeton_license_sha,
                            princeton_license_text,
                        ),
                    )
                    con.execute(
                        "INSERT INTO source_asset VALUES (?, ?)",
                        ("frames.json", _json_text(frames)),
                    )
                    _insert_synsets(con, archive, archive_members, synset_relations, counters)
                    _insert_entries(con, archive, archive_members, sense_relations, counters)
                    con.executemany(
                        "INSERT INTO synset_relation VALUES (?, ?, ?, ?)",
                        synset_relations,
                    )
                    con.executemany(
                        "INSERT INTO sense_relation VALUES (?, ?, ?, ?)",
                        sense_relations,
                    )
                    con.executemany(
                        "INSERT INTO archive_member VALUES (?, ?, ?, ?)",
                        archive_members,
                    )
                    counts = _actual_counts(con, counters, len(archive_members))
                    _validate_database(con)
                    if expected_counts is not None:
                        _compare_expected(counts, expected_counts)
                    manifest = {
                        "version": VERSION,
                        "source_id": SOURCE_ID,
                        "release": RELEASE,
                        "tag_commit": TAG_COMMIT,
                        "archive_name": ARCHIVE_NAME,
                        "archive_url": ARCHIVE_URL,
                        "archive_sha256": archive_sha256,
                        "archive_bytes": archive_bytes,
                        "license_declaration": LICENSE_DECLARATION,
                        "attribution": ATTRIBUTION,
                        "license_notices": [
                            {"filename": oewn_license_path.name, "sha256": oewn_license_sha},
                            {
                                "filename": princeton_license_path.name,
                                "sha256": princeton_license_sha,
                            },
                        ],
                        "counts": counts,
                        "validation": {
                            "zip_crc": "PASS",
                            "sqlite_integrity": "PASS",
                            "foreign_keys": "PASS",
                            "sense_synset_pos": "PASS",
                            "synset_member_alignment": "PASS",
                            "all_synsets_referenced": "PASS",
                            "pinned_counts": "PASS"
                            if expected_counts is not None
                            else "NOT_REQUESTED",
                        },
                    }
                    con.execute(
                        """
                        INSERT INTO source_manifest VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            SOURCE_ID,
                            RELEASE,
                            TAG_COMMIT,
                            ARCHIVE_NAME,
                            ARCHIVE_URL,
                            archive_sha256,
                            archive_bytes,
                            VERSION,
                            LICENSE_DECLARATION,
                            ATTRIBUTION,
                            _json_text(manifest),
                        ),
                    )
                if stat.S_IMODE(destination.stat().st_mode) != 0o600:
                    raise ValueError("SQLite artifact permissions are not 0600")
            finally:
                con.close()
    except Exception:
        if created:
            for suffix in ("", "-journal", "-wal", "-shm"):
                try:
                    Path(str(destination) + suffix).unlink()
                except FileNotFoundError:
                    pass
        raise
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--oewn-license", type=Path, required=True)
    parser.add_argument("--princeton-license", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        manifest = import_archive(
            args.archive,
            args.output,
            args.oewn_license,
            args.princeton_license,
        )
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error, zipfile.BadZipFile) as exc:
        sys.stderr.write(f"OEWN import failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    counts = manifest["counts"]
    print(
        "Private OEWN SQLite sidecar: "
        f"{counts['lemmas']} lemmas, {counts['lexical_entries']} entries, "
        f"{counts['senses']} senses, {counts['synsets']} synsets."
    )
    print(f"Archive SHA-256: {manifest['archive_sha256']}")
    print("No learning units or learner state were changed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
