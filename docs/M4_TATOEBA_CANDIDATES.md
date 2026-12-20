# Private Tatoeba sentence-pair candidates

Follows the [supplemental sense catalog](M4_SUPPLEMENTAL_CATALOG.md)
and its [morphology sidecar](M4_SUPPLEMENTAL_MORPHOLOGY.md), tracking
#187. This offline extractor produces candidate English/Persian
sentence pairs for existing supplemental headwords. It does not import
the textbook 504 sentences, approve translations or create lessons.

## Source structure and license handling

Use the official [Tatoeba downloads](https://tatoeba.org/en/downloads)
and the current [Terms of Use](https://tatoeba.org/en/terms_of_use).
The download page states that the text exports are under CC BY 2.0 FR,
with a subset also available under CC0 1.0. The detailed sentence
export includes sentence ID, language, text, owner username and dates.
The base export identifies original sentences (base 0) and the sentence
from which a translation was made; the links export records sentence
translation links.

The extractor requires all four exact archives, pinned by SHA-256:

- `sentences_detailed.tar.bz2`: sentence text, language, username and dates;
- `links.tar.bz2`: linked sentence pairs;
- `sentences_base.tar.bz2`: original/translation lineage;
- `sentencesCC0.tar.bz2`: the CC0 subset.

Each archive must contain exactly one TSV data member. The parser filters
the selected English and translation language codes, requires the
English sentence to be an original (base 0), requires the translation's
base ID to equal that English sentence ID, and requires an explicit
Tatoeba link between them. It does not treat a merely related translation
chain as a direct pair.

A sentence in the CC0 export is marked CC0 1.0; other text-export
sentences are marked CC BY 2.0 FR. Tatoeba's archives are generated
independently, so their contents are not guaranteed to represent one
atomic snapshot. A selected-language CC0 record absent from Detailed is
counted and excluded: without a Detailed record it cannot enter the
candidate corpus. For records present in both exports, sentence ID,
language and exact text must agree; a language or text mismatch stops
extraction with the CC0 row number and sentence ID. A Detailed-only
record is never inferred to be CC0. For CC BY sentences the detailed
export's username is required and retained with a sentence-specific
Tatoeba URL. An empty username or the TSV null marker `\N` is missing
attribution, not a contributor name; such a CC BY pair is excluded if
either side lacks a username. For CC0 text, the same null marker is
normalized to a null author because attribution is not required by that
license. The extractor rejects a CC BY English original paired with a
CC0 translation, since that would remove the original's attribution
condition from a derivative. It preserves the license separately for
both sides of each pair. Leading/trailing whitespace in non-empty source
sentences is preserved exactly; a trimmed view is used only for complete-
sentence validation, and token offsets are mapped back to the original
text. Whitespace-only detailed records are rejected with their row number;
whitespace-only translations are excluded from candidate pairs. Audio is
not read or reused.

Tatoeba's Terms require author attribution for CC BY text and explain
that sentence/translation accuracy is not professionally guaranteed.
Consequently every result remains
`NEEDS_BILINGUAL_AND_SENSE_REVIEW`; the tool does not certify the
license status of each contribution, the linguistic quality of a
sentence, or the accuracy of a Persian translation. The owner must
review candidate content and current source terms before any reuse.
If attribution or license lineage is uncertain, do not use the pair.

## Matching and limits

The catalog is pinned and must be the provisional private supplemental
sense catalog. Candidate matching uses the project's canonical English
tokenizer and requires the exact lowercase headword exactly once in a
complete sentence of at least four tokens ending in punctuation.
Inflections and morphological variants are not guessed. A candidate is
associated with every sense ID sharing that headword; the extractor
does not decide which sense is expressed. Reviewers must assign the
appropriate sense and reject contextually wrong matches.

Candidates are ordered deterministically by headword and sentence IDs.
The default cap is five pairs per headword (configurable from 1 to 50).
Counts distinguish direct pairs examined, license-incompatible pairs,
missing required attribution, CC0 records absent from Detailed,
ambiguous/invalid target occurrences and headwords with no candidates.
These are extraction diagnostics, not a quality ranking.

## Local run

Download the four official text archives locally. Record their exact
release date/identifier and SHA-256 values. Select the actual Tatoeba
ISO 639-3 code for Persian from the export; do not guess between
language varieties.

```bash
root="$HOME/konkeroo-private"
uv run --dev python -m english_exam.m4_tatoeba_candidates \
  --catalog "$root/contextual/supplemental-sense-catalog.json" \
  --catalog-sha256 CATALOG_SHA256 \
  --sentences-detailed /private/sentences_detailed.tar.bz2 \
  --sentences-detailed-sha256 DETAILED_SHA256 \
  --links /private/links.tar.bz2 \
  --links-sha256 LINKS_SHA256 \
  --sentences-base /private/sentences_base.tar.bz2 \
  --sentences-base-sha256 BASE_SHA256 \
  --sentences-cc0 /private/sentencesCC0.tar.bz2 \
  --sentences-cc0-sha256 CC0_SHA256 \
  --source-release TATOEBA_RELEASE_ID \
  --translation-language PERSIAN_ISO639_3 \
  --max-per-headword 5 \
  --output "$root/contextual/tatoeba-sentence-candidates.json"
```

Use fresh private output, private parent permissions and POSIX mode
0600. The report contains sentence text, translations, contributor
usernames, sentence URLs, license IDs and all four archive pins; never
commit it or put it in public logs. No web requests occur at runtime.

Synthetic tests cover direct lineage and links, reciprocal/duplicate
links, CC BY and CC0 combinations, author attribution, repeated and
short target contexts, missing base records, independently generated
CC0/Detailed export skew, inconsistent overlapping CC0 records, digest
validation, deterministic output and exclusive private creation.
No actual Tatoeba archive or 504 textbook content has been imported in
this milestone. No new learning units, scheduler, grading, XP, learner
database, eligibility gate, schema or release behavior changes.

## Provisional lesson coverage diagnostics

For the pinned owner-only affix ledger and its four captured archives,
run the same lesson evidence scanner with `--coverage-only`:

```bash
root="$HOME/konkeroo-private"
uv run --locked --no-sync python -m english_exam.m4_tatoeba_lesson_evidence \
  --ledger "$root/artifacts/oewn-affix-review-ledger-r1.json" \
  --archive-root "$root" \
  --coverage-only \
  --output "$root/artifacts/tatoeba-lesson-coverage-r1.json"
```

The opt-in mode writes a fresh mode-0600 counts-only report, version
`tatoeba-provisional-lesson-coverage-v1`. It reuses the same archive
validation, tokenizer, direction of links, context checks and cap as
ordinary candidate extraction. Ordinary evidence output is unchanged.
It does not emit sentence text, sentence IDs, contributor names or
candidate records. Keep the report private because it identifies the
owner's target inventory and capture hashes.

Each headword has explicit zero-initialized counters:

- `english_sentences`: distinct English Detailed records containing the
  exact case-insensitive target token, regardless of context validity.
- `linked_english_sentences`: distinct matching English records with at
  least one explicit English-to-Persian link to a Detailed record.
- `linked_pairs`: distinct matching link pairs; reciprocal-only rows
  are not inferred or used, and repeated link rows are deduplicated.
- `direct_pairs`, `reverse_direct_pairs`, `other_lineage_pairs`:
  mutually exclusive partitions of linked pairs. Direct requires an
  original English sentence with Persian translated from it; reverse
  requires the opposite. Other includes unknown and shared base IDs.
  Reverse and other pairs are counted but never admitted.
- `license_incompatible_pairs`, `missing_attribution_pairs`,
  `eligible_direct_pairs`: partition of direct pairs, in filter order.
- `invalid_context_pairs`, `valid_pairs_before_limit`: partition of
  eligible direct pairs after the existing complete-sentence check.
- `retained_pairs`, `excluded_by_limit`: partition of valid pairs.
  Retained counts must agree with the ordinary candidate selection.

Counts are per headword, not per lesson or sense. A pair containing
multiple targets contributes to each applicable headword. Sentence
counts are distinct record IDs, not deduplicated text. A linked pair
is not evidence of a correct translation, and counts do not imply
rights or sense approval. No inflections, derived words or transitive
links are inferred in this exact-token baseline. A separate
validated-form diagnostic is needed before comparing morphological
coverage. This opt-in scan adds time; it uses the existing in-memory
database rather than writing an extra sentence database to disk.

## Original English-only lesson evidence

The pinned provisional lesson ledger can also be used without a
Persian link. This separate scanner requires the pinned Detailed,
Base and CC0 captures, not Links:

```bash
root="$HOME/konkeroo-private"
uv run --locked --no-sync python -m english_exam.m4_tatoeba_english_evidence \
  --ledger "$root/artifacts/oewn-affix-review-ledger-r1.json" \
  --archive-root "$root" \
  --output "$root/artifacts/tatoeba-original-english-lesson-evidence-r1.json"
```

Only original English records (base ID zero) qualify. Translations
into English and records with unknown base are excluded rather than
assuming their upstream rights. The same complete-sentence, exact-token,
CC0 overlap and required-attribution checks apply. For each headword,
deduplicate eligible sentences by casefolded whitespace-normalized text,
retaining the original record with the lowest ID. Cap at five distinct
contexts per headword in ascending ID order; this is not a pedagogical
ranking. Punctuation remains part of the deduplication key.

The report includes per-headword counts of matches, non-original records,
missing attribution, invalid context, duplicates, valid unique records
before the cap, cap exclusions and retained records. Counts overlap when
a sentence contains multiple targets. Each retained row preserves exact
English text, offsets, source sentence ID, contributor, modification
date, URL, declared license, base ID and proposed lesson IDs. Translation
and selected lesson ID remain null. A later Persian translation must
record its separate authorship and modification provenance, not be
attributed to the English contributor or represented as a Tatoeba
translation.

The output is private, exclusive and mode 0600; no archive or sentence
content is committed. The original-English path is not a rights audit:
base zero is an export claim, not proof of independent authorship.
Review the source and applicable terms before reuse. No runtime catalog,
learning state, grading or scheduling changes. The bilingual extractor
and its coverage report remain separate.

## Lesson-specific heuristic shortlist

Pass `--ranked` to the original English-only scanner, writing a new
private output file. The default mode preserves the original baseline.
The ranked version evaluates every structurally eligible unique
headword/record pair before applying a limit of five per lesson,
rather than five per headword. It uses each lesson's provisional
study and practice English examples as its reference. No additional
download, model, dependency, or private content in Git is required.

The deterministic base score is a deliberately uncalibrated heuristic:

- 30 points for 7–16 tokens, 20 for other lengths from 4–24, zero otherwise.
- 15 points per shared non-stopword reference token, capped at 45.
- 15 points if a simple punctuation-boundary proxy finds no internal
  sentence boundary (abbreviations can cause false positives).
- Two points per distinct non-stopword context token, capped at 10.

The target itself is excluded from overlap and diversity. After each
selection, subtract up to 30 points according to maximum Jaccard
similarity of content token sets with already selected contexts.
Ties prefer the lower sentence ID. All quantities are integer and
each choice exposes the components, shared tokens, penalty, and rank.
These signals do not establish meaning, naturalness, CEFR difficulty,
domain relevance, or source rights. The examples used as references
are themselves provisional. No semantic or legal acceptance is made.

The separate ranked schema contains a deduplicated candidate table
(key: headword plus sentence ID), and `lesson_rankings` with references
to this table, including empty shortlists. Multiple lessons may select
the same row. Headword coverage retains the union across lessons;
`lesson_shortlist_count` counts assignments to shortlists, not unique
rows. Coverage filters before the cap are unchanged. The maximum is
five per lesson, not a global five per word. Every selected lesson ID,
selected Sense ID and translation remains null. Owners must review
the proposed matches, original provenance, translation and rights.

```bash
root="$HOME/konkeroo-private"
uv run --locked --no-sync python -m english_exam.m4_tatoeba_english_evidence \
  --ledger "$root/artifacts/oewn-affix-review-ledger-r1.json" \
  --archive-root "$root" --ranked \
  --output "$root/artifacts/tatoeba-ranked-english-lesson-evidence-r1.json"
```

## Official references

- Tatoeba [Downloads](https://tatoeba.org/en/downloads): export fields,
  language codes, links/base files and declared text licenses.
- Tatoeba [Terms of Use](https://tatoeba.org/en/terms_of_use): author
  attribution, per-sentence licensing and translation-quality caveats.
- Tatoeba [FAQ](https://en.wiki.tatoeba.org/articles/show/faq): general
  attribution guidance for reusing textual data.

Next: run the extractor against one owner-approved local export, review
candidate sentence pairs and translations in small batches, and retain
only approved examples with full attribution. The 504 book's own
sentences remain excluded unless their specific rights allow reuse.

## Experimental sense evidence gate

Use `--sense-profiles /private/profiles.json` with the English scanner.
The private JSON maps lesson IDs to objects containing two arrays of
strings: `positive` and `competing`. Profiles are provisional owner
inputs, not inferred OEWN definitions. Missing profiles abstain.
Only positive evidence without competing evidence enters the lesson
shortlist. Matching uses contiguous case-insensitive tokenizer tokens,
not POS tagging or validated sense disambiguation. Conflicts and absent
evidence abstain. The original and structural baseline candidate rows
remain in the output table alongside new selections; only the lesson
shortlists are gated. No translation or rights approval is inferred.
Keep the profiles and output private. The report records the profile
digest and per-lesson evidence counts. The five-per-lesson limit applies
to the gated shortlist, not the combined candidate table.
