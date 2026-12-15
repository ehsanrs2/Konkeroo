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

## Coverage diagnostics for the pinned provisional lesson ledger

Run the same pinned offline scanner with a separate, fresh report path:

```bash
root="$HOME/konkeroo-private"
uv run --locked --no-sync python -m english_exam.m4_tatoeba_lesson_evidence \
  --ledger "$root/artifacts/oewn-affix-review-ledger-r1.json" \
  --archive-root "$root" \
  --coverage-only \
  --output "$root/artifacts/tatoeba-coverage-diagnostics-r1.json"
```

The count-only private report includes all target headwords (including
zeros), unique English sentence counts, links in either direction,
forward-link sentence counts, direct pair counts and sequential losses
to license, attribution, context validation and the candidate cap.
A pair containing multiple headwords contributes to each word. Regular
noun and verb spelling variants are counted separately, only in
sentences without that exact headword. They are exploratory hypotheses,
not verified inflections, senses or eligible candidates; irregular and
other forms are not exhaustively covered. Reverse-only links are
diagnostic and do not alter extraction eligibility. No original text,
translations, contributor names or sentence IDs are exported.
The default extraction mode and its candidate ordering are unchanged.
The report is private, deterministic, pinned and exclusively created.
