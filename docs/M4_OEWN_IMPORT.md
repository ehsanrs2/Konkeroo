# OEWN 2025 private lexical import

Status: importer and synthetic tests implemented on
`feat/oewn-lexical-import`. GitHub CI passes on Python 3.12: 913 tests
passed, 38 source-dependent tests skipped, and Ruff lint, format and
whitespace checks passed. PR #196 is merged. The first owner-reported import of the actual private
archive completed successfully on 2026-12-12. The owner-reported independent read-only audit also completed successfully. This is not a released vocabulary or learning
catalog.

## Pinned input and local audit

- Source ID: `oewn-core-2025`
- Release: `2025-edition`
- Tag commit: `dc343f2683279ecbb13fab4e2fd778d7b162d287`
- Archive: `english-wordnet-2025-json.zip`
- Expected SHA-256:
  `7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51`
- Declared license: CC BY 4.0 for OEWN contributions, with underlying
  Princeton WordNet terms also applying.
- Required attribution: Princeton WordNet and the Open English WordNet
  team; do not imply Princeton endorsement.

The owner-reported local audit found 73 JSON members: 27 `entries-*.json`
shards, 45 Synset JSON files and `frames.json`. The archive itself contains
no license files. The local structural counts were 128,009 distinct lemma
spellings, 135,969 lexical entries, 185,129 Senses and 107,519 Synsets.
These counts are different kinds of identity and must not be conflated.

The deep audit reported zero duplicate Sense IDs, zero unresolved
Sense-to-Synset references, zero unreferenced Synsets, zero Sense/Synset
POS mismatches, zero malformed or dangling audited relations, zero
self-references and zero duplicate relation targets. These are structural
findings, not semantic approval.

## First real import (owner-reported, 2026-12-12)

- Output: `artifacts/oewn-core-2025-r1.sqlite3` (private, outside Git).
- Size: 252,227,584 bytes; permissions: 0600.
- SQLite SHA-256: `59f64b60ab79caa0febfbf723198d0f6bc52d1f3deffbb86c9cfed83b1be4606`.
- `LICENSE.md` SHA-256: `672cc8b5663e8dc74c4b07a9dcf477193853575b119908fd3dc0aeeb60a9dbbb`.
- `WNDB_License.txt` SHA-256: `df30ec18fbabcdaf031b79ea026d3e6b959010cffe6dd7be9ac137822175b904`.
- Local output reports 128,009 lemmas, 135,969 entries, 185,129 senses,
  107,519 synsets and `OEWN_IMPORT_COMPLETE`. The importer checks passed
  as a condition of successful exit. The actual SQLite bytes have not
  been independently inspected in this chat.
- Independent local audit reported `OEWN_R1_SOURCE_AUDIT_COMPLETE`,
  73 archive members, 4,473 forms, 43,534 pronunciations, 107,524
  definitions, 49,596 examples, 185,129 Synset member rows, 115,893
  metadata rows, 113,629 Sense relation edges and 131,098 Synset relation
  edges. All seven import manifest validations were PASS. Evidence is
  the owner's log, not a direct inspection of private bytes in chat.
  Semantic and redistribution review remain separate.

## Identity and normalization contract

1. Preserve each lemma exactly as supplied.
2. OEWN does not provide a separate lexical-entry ID. The importer creates
   a deterministic ID from the versioned tuple `(lemma, source_pos)` and
   labels it importer-generated.
3. Preserve `source_pos` verbatim. In particular, `n-1` and `n-2`,
   `v-1` and `v-2`, and `a-1` and `a-2` remain distinct entries.
4. Derive `normalized_pos` as a secondary field:
   - `n`, `n-1`, `n-2` -> `noun`
   - `v`, `v-1`, `v-2` -> `verb`
   - `a`, `a-1`, `a-2`, `s` -> `adjective`
   - `r` -> `adverb`
5. `s` remains the source POS and is additionally marked as an adjective
   satellite. It is not rewritten to `a`.
6. Sense IDs and Synset IDs remain authoritative source identifiers.
   Sense relations target Sense IDs; Synset relations target Synset IDs.
7. Forms and pronunciations belong to lexical entries, not individual
   Senses. Pronunciation values, varieties and raw records are retained.
8. Definitions, examples, members, unknown Synset metadata, and all raw
   entry/Sense/Synset JSON are retained. Structured examples are not
   flattened or guessed into plain text.

## SQLite sidecar

The importer creates a separate private SQLite artifact with:

- `source_manifest`, `license_notice`, `archive_member` and `source_asset`
  for source identity, notice text/digests, member checksums and `frames.json`;
- `lemma` and `lexical_entry` for exact lemma identity and source/normalized
  POS;
- `lexical_form` and `pronunciation` for entry-level forms and sounds;
- `sense` and `sense_relation` for Sense identity and Sense-to-Sense edges;
- `synset`, `synset_definition`, `synset_example`, `synset_member` and
  `synset_metadata` for Synset content;
- `synset_relation` for Synset-to-Synset edges.

Foreign keys enforce the two relation namespaces independently. Every
unrecognized field remains in the corresponding raw JSON record; unknown
POS codes are rejected rather than silently normalized.

## Validation performed by the importer

- Verify the exact pinned archive SHA-256 before parsing.
- Verify ZIP CRC, reject duplicate archive member names, and require the
  exact 73-member inventory.
- Reject duplicate JSON object keys, malformed records and unknown POS
  values.
- Validate all Sense and Synset relation targets through foreign keys.
- Reject self-relations and duplicate relation targets.
- Check Sense/Synset normalized POS compatibility.
- Check that each Sense's lexical lemma occurs among its Synset members.
- Require every Synset to be referenced by at least one Sense.
- Compare lemma, entry, Sense, Synset, form/pronunciation, POS and relation
  counts with the pinned local audit.
- Run SQLite `integrity_check` and `foreign_key_check`.
- Create the output exclusively with mode `0600`; require a private output
  directory (mode `0700` or stricter). A failed import removes its partial
  database. Existing outputs are never overwritten.
- Store a deterministic manifest containing the archive pin, license notice
  digests, counts and validation results.

## Local setup and execution

Run from the project root. Unset a mismatched inherited environment so
`uv` uses this checkout's `.venv`:

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
uv sync --locked --dev

private="$HOME/konkeroo-private"
root="$private/sources/oewn"
artifacts="$private/artifacts"
mkdir -p "$root" "$artifacts"
chmod 700 "$private" "$private/sources" "$root" "$artifacts"
```

The ZIP does not bundle license notices. Download the two notices from
the exact release commit and retain them beside the archive:

```bash
commit="dc343f2683279ecbb13fab4e2fd778d7b162d287"

curl -fL --retry 3 --proto '=https' --tlsv1.2 \
  "https://raw.githubusercontent.com/globalwordnet/english-wordnet/$commit/LICENSE.md" \
  -o "$root/LICENSE.md"

curl -fL --retry 3 --proto '=https' --tlsv1.2 \
  "https://raw.githubusercontent.com/globalwordnet/english-wordnet/$commit/WNDB_License.txt" \
  -o "$root/WNDB_License.txt"

sha256sum "$root/LICENSE.md" "$root/WNDB_License.txt"
```

Run the importer to a fresh filename:

```bash
uv run --locked --dev python -m english_exam.m4_oewn_import \
  --archive "$root/english-wordnet-2025-json.zip" \
  --oewn-license "$root/LICENSE.md" \
  --princeton-license "$root/WNDB_License.txt" \
  --output "$artifacts/oewn-core-2025-r1.sqlite3"
```

The importer has no configurable release override in its CLI: it is pinned
to the exact OEWN 2025 archive digest, member inventory and audit counts.
A different archive requires a separately reviewed importer revision.

Run the focused checks:

```bash
uv run --locked --dev python -m pytest -q -ra tests/test_m4_oewn_import.py
uv run --locked --dev ruff check \
  src/english_exam/m4_oewn_import.py \
  tests/test_m4_oewn_import.py
```

Optional read-only inspection:

```bash
uv run --locked --dev python - <<'PY'
import sqlite3
from pathlib import Path

db = Path.home() / "konkeroo-private/artifacts/oewn-core-2025-r1.sqlite3"
with sqlite3.connect(f"file:{db}?mode=ro", uri=True) as con:
    print("integrity:", con.execute("PRAGMA integrity_check").fetchone()[0])
    print("counts:", con.execute(
        "SELECT json_extract(manifest_json, '$.counts') "
        "FROM source_manifest WHERE source_id='oewn-core-2025'"
    ).fetchone()[0])
    print("POS variants:", con.execute(
        "SELECT source_pos, COUNT(*) FROM lexical_entry "
        "GROUP BY source_pos ORDER BY source_pos"
    ).fetchall())
PY
```

## Synthetic test coverage

The tests exercise:
- multiple POS entries for one lemma;
- preservation of `n-1` and `n-2`;
- satellite adjective handling;
- entry forms and pronunciation varieties;
- raw unknown fields and structured examples;
- Sense and Synset relation direction;
- bad archive digest and unexpected members;
- duplicate JSON keys and unknown POS;
- dangling Sense/Synset relations and unreferenced Synsets;
- POS mismatch, exclusive output and private permissions.

The synthetic fixture is not a substitute for importing and auditing the
owner's pinned 2025 archive. The first real run must report the exact counts
above before this checkpoint can be marked complete.

## Scope and rights boundary

This is a private lexical reference sidecar only. It does not create
Konkeroo learning units, select exam vocabulary, translate meanings, author
sentences, rank adaptive queues, transfer mastery, or change scheduler,
grading, XP, eligibility gates or release behavior.

Nonkid remains a separate source and import. Its rank, definitions, main
meaning, example and URL must not be merged into OEWN fields. Nonkid says
its definitions are grounded on OEWN, so they are not independent semantic
corroboration. Cross-source mappings require separate POS- and Sense-aware
review. Nonkid's wordfreq-derived rank also retains its separate upstream
licensing/attribution review gate.

## Exit criteria

- [x] OEWN 2025 archive digest, ZIP integrity and JSON schema audits checked
      locally by the owner.
- [x] Pinned importer and synthetic tests implemented on the feature branch.
- [x] GitHub CI passes on Python 3.12 (913 passed, 38 source-dependent skipped;
      Ruff lint, format and whitespace checks pass).
- [x] Download and retain both upstream license notices with local hashes (owner-reported).
- [x] Import the owner's pinned archive to a fresh private SQLite artifact (owner-reported).
- [x] Importer validation and permissions passed on the real archive (owner-reported);
      independent audit reported complete.
- [x] Independent source audit completed (owner-reported log).
- [ ] No runtime or learner-facing behavior changed.
