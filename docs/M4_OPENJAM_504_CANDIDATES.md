# Private Openjam 504 candidate import

Tracks #187. The pinned [Openjam](https://github.com/amirj4m/openjam)
snapshot contains a 504 Essential book layer: 504 headwords arranged
as 42 lessons of 12 words. Its core data joins 1,046 senses to English
definitions/examples and Persian meanings/examples. These examples are
Openjam's generated data, not the 504 textbook's original sentences.

## Provenance assessment

The Openjam repository contains an MIT LICENSE and its book metadata
attributes the headword list to
[shahsuvarli/504-essential-words](https://github.com/shahsuvarli/504-essential-words).
That source repository's README declares MIT, but no separate LICENSE
file was present at the pinned source commit. The Openjam
ATTRIBUTION.md is labeled v0.1.0 (planned) and does not document the
504 book layer. The book metadata and books README describe definitions
and examples as original/generated, but the provenance chain still
needs owner review.

There is also a translation-review discrepancy: Openjam
ATTRIBUTION.md says AI-generated translation batches are reviewed by a
native speaker, while INTEGRATION.md says Persian translations are not
yet human-reviewed. The importer preserves this conflict and marks
the candidate pack and headword inventory UNVERIFIED. It cannot be
used by the production curriculum until the owner resolves rights and
content review. The repository's MIT declaration alone is not treated
as proof of rights over the underlying textbook compilation.

The original 504 textbook example sentences are not included. Only the
separately described Openjam definitions, generated English examples,
Persian meanings and Persian example translations are candidates.
Independent bilingual, semantic, register and pedagogical review is
required.

## Pinned upstream snapshot

- Openjam commit:
  `e05622665494f18d414190b5f738dc1eb4b414fa`
- Word-list source commit:
  `587cf5f6b16b2729cee47dcec3364a09df81c1ef`

The importer checks Git blob SHA-1 values for nine exact source files,
then records SHA-256 and byte counts in both private outputs. It uses
no network at runtime and rejects changed files or commits.

## Local download and import

```bash
root="$HOME/konkeroo-private"
mkdir -p "$root/sources/openjam" "$root/sources/504-word-list"

openjam="https://raw.githubusercontent.com/amirj4m/openjam/e05622665494f18d414190b5f738dc1eb4b414fa"
wordlist="https://raw.githubusercontent.com/shahsuvarli/504-essential-words"
wordlist_commit="587cf5f6b16b2729cee47dcec3364a09df81c1ef"

curl -fL "$openjam/LICENSE" -o "$root/sources/openjam/LICENSE"
curl -fL "$openjam/ATTRIBUTION.md" -o "$root/sources/openjam/ATTRIBUTION.md"
curl -fL "$openjam/books/504-essential/meta.json" -o "$root/sources/openjam/504-meta.json"
curl -fL "$openjam/books/504-essential/words.json" -o "$root/sources/openjam/504-words.json"
curl -fL "$openjam/data/json/words_en.json" -o "$root/sources/openjam/words_en.json"
curl -fL "$openjam/data/json/translations_fa.json" -o "$root/sources/openjam/translations_fa.json"
curl -fL "$openjam/INTEGRATION.md" -o "$root/sources/openjam/INTEGRATION.md"
curl -fL "$openjam/books/README.md" -o "$root/sources/openjam/books-README.md"
curl -fL "$wordlist/$wordlist_commit/README.md" -o "$root/sources/504-word-list/README.md"

uv run --dev python -m english_exam.m4_openjam_504_candidates \
  --license "$root/sources/openjam/LICENSE" \
  --attribution "$root/sources/openjam/ATTRIBUTION.md" \
  --book-meta "$root/sources/openjam/504-meta.json" \
  --book-words "$root/sources/openjam/504-words.json" \
  --words-en "$root/sources/openjam/words_en.json" \
  --translations-fa "$root/sources/openjam/translations_fa.json" \
  --integration "$root/sources/openjam/INTEGRATION.md" \
  --books-readme "$root/sources/openjam/books-README.md" \
  --word-list-readme "$root/sources/504-word-list/README.md" \
  --openjam-commit e05622665494f18d414190b5f738dc1eb4b414fa \
  --word-list-commit 587cf5f6b16b2729cee47dcec3364a09df81c1ef \
  --headwords-output "$root/lexical/konkeroo_504_headwords_openjam_unverified_v1.json" \
  --candidates-output "$root/contextual/konkeroo_504_candidates_openjam_private_v1.json"
```

Both outputs are created exclusively with POSIX mode 0600:

- the headword inventory is compatible with the descriptive supplemental
  overlap audit and remains `rights_status=UNVERIFIED`;
- the candidate pack contains each lesson/order, word and sense IDs,
  POS, English definition/example, Persian meaning/example, source pins
  and review warnings.

The pinned snapshot currently contains 504 unique words and 1,046
senses, with a Persian meaning and example for every sense. Only 580
English examples contain the exact headword exactly once; 465 contain
no exact headword token and one repeats it. These are flags for
morphological/context review, not evidence that those examples are
wrong or right.

## Next local analysis

Use the generated headword inventory with
[M4_SUPPLEMENTAL_OVERLAP.md](M4_SUPPLEMENTAL_OVERLAP.md) to calculate
its descriptive overlap with the exam corpus and existing lesson bank.
Do not change its UNVERIFIED rights status to LOCAL_ANALYSIS_REVIEWED
until the source and rights evidence have been independently accepted.
The candidate pack is not yet an input to the runtime or the existing
sense catalog. A separate reviewed-content adapter is required after
bilingual and rights review.

All source files and generated candidate outputs remain private and
must not be committed. No textbook sentence text, new learning unit,
scheduler, grading, XP, learner DB, schema or release behavior is added.
