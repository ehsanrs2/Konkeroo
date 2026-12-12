# External lexical source review and reproducible manifest

Refs #187. Research checkpoint: 2026-12-08. This document records source
identity, public metadata, licensing claims, upstream dependencies and the
local acquisition gate. It is not a source import, rights opinion, semantic
approval or curriculum release.

## Decision

Use two complementary sources, not two independent votes about meaning:

1. **Open English WordNet (OEWN) 2025 core** is the lexical-identity layer:
   word forms, lexical entries, senses/synsets and semantic relations.
2. **Nonkid 5,000 common words** is a supplemental teaching-oriented layer:
   frequency rank, plain-English definition, main-meaning summary and an
   example. Its definitions are AI-assisted and grounded on OEWN, so it is
   not independent semantic corroboration of OEWN.
3. **wordfreq** is an upstream dependency of Nonkid's rank ordering, not a
   third independent vocabulary list. Preserve this provenance and its
   separate data-license notices.

Do not merge headwords into one sense, transfer exam frequency into source
frequency, or count OEWN and Nonkid as independent agreement. Keep each
source's identities and revisions separate. A cross-source match is a
candidate mapping requiring sense-level review.

## Source register

### OEWN 2025 core

| Field | Recorded value |
| --- | --- |
| Source ID | `oewn-core-2025` |
| Publisher/project | Global WordNet Association, Open English WordNet team |
| Repository | https://github.com/globalwordnet/english-wordnet |
| Release tag | `2025-edition` |
| Tag commit | `dc343f2683279ecbb13fab4e2fd778d7b162d287` |
| Release date | 2025-12-31 |
| Canonical data asset | `english-wordnet-2025-json.zip` |
| Release asset URL | https://github.com/globalwordnet/english-wordnet/releases/download/2025-edition/english-wordnet-2025-json.zip |
| Asset bytes | 9,986,555 |
| Asset SHA-256 | `7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51` |
| Source format | JSON export in ZIP |
| Published core counts | 135,969 words; 107,519 synsets; 355,064 relations |
| Declared license | CC BY 4.0, with underlying Princeton WordNet license terms |
| Required attribution | Princeton WordNet and the Open English WordNet team |

The 2025 core release contains common nouns, verbs, adjectives and
adverbs. The 2025+ variant adds a curated selection of proper nouns from
Open English Namenet; it is not the initial choice for a vocabulary
learning corpus. The repository README states that OEWN is a lexical
network, groups words into synsets and links them with relations such as
hypernymy, antonymy and meronymy. It also cautions that the resource may
differ in quality from Princeton WordNet and that automatically generated
contributions are not accepted without manual validation.

The repository's `LICENSE.md` says the resource is derived from Princeton
WordNet, that the original Princeton terms apply to the underlying data,
and that the OEWN team's contributions are CC BY 4.0. The companion
`WNDB_License.txt` preserves the Princeton WordNet copyright/disclaimer
and notice conditions. Retain both notices with any local copy and any
future distribution. Do not imply Princeton endorsement. This record is
not a legal opinion.

**Local acquisition and audit (owner-reported, 2026-12-08):** the downloaded
archive SHA-256 matches the exact release digest above and ZIP integrity
verification passed. The archive contains 73 JSON members: 27 entry shards,
45 Synset files and frames.json; no license files are bundled. The local
audit found 128,009 distinct lemmas, 135,969 lexical entries, 185,129
Senses and 107,519 Synsets. It also reported 7,349 multi-POS lemma entries,
3,084 entries with forms, 32,473 entries with pronunciations and 43,534
pronunciation items. The deep audit found no duplicate Sense IDs, unresolved
Sense references, unreferenced Synsets, POS mismatches, malformed or dangling
audited relations, self-references or duplicate relation targets. These are
structural results, not semantic approval. Both upstream notices have now been downloaded and hashed locally. See
[M4_OEWN_IMPORT.md](M4_OEWN_IMPORT.md) for the successful owner-reported
real import, database digest and completed owner-reported independent audit.

### Nonkid 5,000 common English words

| Field | Recorded value |
| --- | --- |
| Source ID | `nonkid-common-5000` |
| Publisher | Nonkid |
| Source page | https://nonkid.com/open-data |
| CSV URL | https://nonkid.com/data/nonkid-simple-definitions-5000.csv |
| Published dataset size | 5,000 words; page reports 1,348 KB |
| Page's last-updated date at research time | 2026-12-06 |
| Declared license | CC BY 4.0 for all files on the open-data page |
| Attribution requested | `Data: Nonkid (https://nonkid.com), CC BY 4.0` |
| Refresh policy | Files are refreshed weekly |
| Exact file SHA-256 | `a53e1d2c9bfdc852730681e574ec163462d5c1ff5a63d89a76ee70ec1f1309fa` |
| Exact byte length | 1,380,019 bytes |
| Retrieval date | 2026-12-08 (exact UTC time and HTTP validators not captured) |
| Immutable upstream revision | None published on the page |

The publisher describes the CSV columns as:

- `rank`: 1 is most common;
- `word`: headword;
- `parts_of_speech`: up to three, most common first;
- `short_definition`: one or two plain-English sentences;
- `main_meaning`: the most common sense, in a few words;
- `example`: an example sentence;
- `url`: the full Nonkid explanation.

The publisher says definitions are written with help from AI language
models, grounded on OEWN, and checked automatically for style and
accuracy problems. It explicitly says mistakes are possible. It says
word order by frequency comes from the open `wordfreq` project. The
page's CC BY 4.0 statement is the publisher's declared license for its
files; it does not remove the need to preserve upstream provenance or
check any rights in upstream-derived fields.

**Important dependency caveat:** Nonkid does not identify a precise
`wordfreq` version, commit, language/corpus configuration or extraction
method for this ranking on the open-data page. The `wordfreq` README says
its frequency data is a snapshot through about 2021 and is unlikely to be
updated. Its `LICENSE.txt` applies Apache 2.0 to code; its `NOTICE.md`
says the included data files may be redistributed under CC BY-SA 4.0 and
records multiple upstream data sources and attribution requirements.
Therefore keep Nonkid's rank field and any derived ranking out of a
redistributed product until the rank's upstream licensing/attribution
compatibility is reviewed. This is a provenance/legal-review flag, not
a conclusion that Nonkid's published CC BY 4.0 declaration is invalid.

**Local snapshot and audit (owner-reported, 2026-12-08):** captured as
`nonkid-simple-definitions-5000-20261208.csv`, 1,380,019 bytes, SHA-256
`a53e1d2c9bfdc852730681e574ec163462d5c1ff5a63d89a76ee70ec1f1309fa`.
CSV parsing found exactly 5,000 rows and 5,000 unique words, no duplicate
headwords, no invalid or empty fields, and continuous ranks 1–5,000. The
actual header matches the seven documented columns. The exact UTC retrieval
time, ETag and Last-Modified headers were not recorded, and the publisher
does not provide an immutable upstream revision. Preserve this captured
snapshot unchanged; a later weekly refresh must receive a new filename and
digest.

### wordfreq provenance record

| Field | Recorded value |
| --- | --- |
| Project | https://github.com/rspeer/wordfreq |
| Repository | `rspeer/wordfreq` |
| Code license | Apache License 2.0 (`LICENSE.txt`) |
| Data notice | `NOTICE.md` identifies included data files as CC BY-SA 4.0 and lists upstream corpora |
| Data freshness statement | README describes a snapshot through about 2021 and says data is unlikely to be updated |
| Nonkid's declared use | Frequency ordering for its 5,000-word CSV |
| Exact version/configuration used by Nonkid | Not disclosed on the Nonkid open-data page |

Do not treat the Apache code license as the license of the bundled
frequency data. Preserve the author and source attributions from
`NOTICE.md` if any wordfreq-derived material is later used.

## Acquisition and verification procedure

Keep downloaded sources outside Git in the private artifact directory.
Do not commit source archives, CSV contents, extracted headwords, or
private corpus matches.

### OEWN

Download the pinned JSON release asset and verify the published digest:

```bash
root="$HOME/konkeroo-private/sources/oewn"
mkdir -p "$root"
chmod 700 "$HOME/konkeroo-private" "$HOME/konkeroo-private/sources" "$root"
curl -fL --retry 3 --proto '=https' --tlsv1.2 \
  'https://github.com/globalwordnet/english-wordnet/releases/download/2025-edition/english-wordnet-2025-json.zip' \
  -o "$root/english-wordnet-2025-json.zip"
echo '7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51  english-wordnet-2025-json.zip' \
  | (cd "$root" && sha256sum -c -)
unzip -t "$root/english-wordnet-2025-json.zip"
```

Fetch `LICENSE.md` and `WNDB_License.txt` from the exact
`2025-edition` tag (commit above) and retain them alongside the archive.
Record their own SHA-256 values in the private acquisition manifest.

### Nonkid

The URL is a weekly-updated file, not an immutable version. Download once
and never overwrite the captured snapshot:

```bash
root="$HOME/konkeroo-private/sources/nonkid"
mkdir -p "$root"
chmod 700 "$HOME/konkeroo-private" "$HOME/konkeroo-private/sources" "$root"
file="$root/nonkid-simple-definitions-5000-20261208.csv"
test ! -e "$file"
curl -fL --retry 3 --proto '=https' --tlsv1.2 \
  'https://nonkid.com/data/nonkid-simple-definitions-5000.csv' \
  -o "$file"
sha256sum "$file"
wc -c "$file"
head -n 2 "$file"
```

Record the UTC retrieval time, URL, response `ETag` and
`Last-Modified` headers if supplied, exact byte length, SHA-256, actual
CSV header, parsed row count, duplicate headwords and encoding. The
published 1,348 KB and 5,000-word claims are not substitutes for these
checks. If the CSV changes later, create a new immutable snapshot with
a new filename and digest; never silently replace the prior one.

## Intended Konkeroo use after rights and review gates

1. Parse OEWN into a private, digest-pinned lexical sidecar. Preserve
   lexical-entry IDs, lemma/forms, POS, sense IDs, synset IDs, definitions,
   examples and relation IDs where present. Inspect the actual archive
   schema before writing the importer; do not assume JSON shape from the
   release filename.
2. Parse Nonkid into a separate private, digest-pinned candidate sidecar.
   Preserve rank as a source-specific ordinal, not as exam frequency or
   a calibrated probability. Retain the original short definition,
   main-meaning text and example with source URL and source digest.
3. Match exact headwords first, then propose POS- and sense-aware
   crosswalks. Exact spelling is not semantic identity. OEWN and Nonkid
   must not count as independent corroboration because Nonkid says its
   definitions are grounded on OEWN.
4. Require bilingual/educational review of meanings and examples,
   and separate rights/attribution review. Keep ambiguous or missing
   sense mappings explicit.
5. Use only approved, provenance-complete sentence material in a
   contextual lesson bank. Do not create learning units, transfer
   mastery, change adaptive-v1 ranking, alter scheduler/gates, or release
   content as part of source acquisition.

## Exit gate for this research checkpoint

- [x] Official OEWN 2025 core release, tag commit, release asset digest,
      published counts and license notices recorded.
- [x] Nonkid open-data page, declared CC BY 4.0, published schema,
      refresh policy and AI/wordfreq provenance recorded.
- [x] wordfreq code/data license distinction and stale-data caveat recorded.
- [x] Download exact OEWN asset locally, verify SHA-256 and ZIP integrity,
      and audit all 73 JSON members and the lexical schema.
- [x] Capture one Nonkid CSV snapshot; record SHA-256, byte length, headers,
      row count, unique headwords, rank continuity and field validity.
- [x] Download and hash the separate OEWN and Princeton license notice files.
- [ ] For future Nonkid acquisitions, record UTC retrieval time and HTTP validators.
      Historical validators/time for this captured snapshot were not recorded.
- [ ] Review Nonkid rank-field upstream licensing/attribution before
      redistribution or product use.
- [ ] Build a deterministic private acquisition manifest; no source data
      or private artifact is committed to Git.

The OEWN and Nonkid source snapshots have been acquired and structurally
audited locally. The OEWN private SQLite sidecar was successfully created
(owner-reported 2026-12-12); Independent OEWN audit subsequently reported complete; Nonkid private import also reported complete on 2026-12-12; see
[M4_NONKID_IMPORT.md](M4_NONKID_IMPORT.md) for the output pin, successful independent CSV audit and descriptive
OEWN crosswalk. Semantic review and exam evidence join remain separate. No source archive, CSV content or generated private
artifact is committed to Git. No runtime, learner database, scheduler,
grading, XP, eligibility gate or release behavior has changed.
