# Supplemental 504 vocabulary: source and overlap review

Tracking #187, parent #95. Owner proposes the 504 vocabulary and
sentence contexts alongside the exam-derived curriculum. This is
descriptive source research, not a curriculum import or a ranking change.

## Source and rights

Candidate reference: [Openjam books layer](https://github.com/amirj4m/openjam/tree/main/books).
Inspected `books/504-essential/words.json` (Git blob
`8384944cefd3b7923f931df7e40a54e32180e697`) and `meta.json` (Git blob
`807659da80b33496650d7134bea79827e1a19f5c`). The retrieved list has
504 unique headwords, 42 groups of 12. This is an external compiled list,
not a verified transcription of a particular textbook edition.
Openjam's repository declares MIT and its metadata describes generated
definitions/translations, but credits a third-party list. The upstream
license was not retrievable. An MIT code license does not establish
rights to third-party textbook material or the original selection/order.
Do not import or distribute the complete source list or original textbook
sentences until the relevant permissions and provenance are resolved.
No imported words, examples, or data files committed in this change.

Alternative sentence source: [Tatoeba downloads](https://tatoeba.org/en/downloads)
and [terms](https://tatoeba.org/en/terms_of_use), default textual license
CC BY 2.0 FR. Check individual sentence provenance, license and author;
retain required attribution, source ID, language, and modifications.
Independent authored examples remain an alternative. No sentence dataset
was imported, and no existing sentence quality has been approved.

## Private descriptive comparison

The newly supplied content SQLite bytes matched
`5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a`.
Read-only integrity check returned ok; foreign key check returned zero.
R1 ZIP matched `9b5b6f601c4d09aa53c834fff97d3657c585918ce839446e5aa5b3b02ccd3e97`;
CRC passed and bank contains 40 distinct lessons. R2 not supplied.
Independent local counting used the inspected existing tokenizer
(lowercase, apostrophe normalization, preserve hyphenated tokens),
source question stems, options and passages counted once, and the same
review/audit mapping pins as the unit lexical profile. Corpus totals
matched 24,724 occurrences and 4,708 surface types. The external
headwords were transcribed from the retrieved JSON for this analysis;
no reusable importer or byte-pinned local source artifact yet.

| Measure | Count |
| --- | ---: |
| External distinct headwords | 504 |
| Exact observed surface types | 141 |
| No exact occurrence | 363 |
| Occurrences of overlapping types | 516 |
| Observed in multiple years | 68 |
| Stem overlap | 39 |
| Option overlap | 88 |
| Passage overlap | 77 |
| Exact eligible vocabulary meaning-recall labels | 41 |
| Matching eligible unit revisions | 47 |
| Both observed and eligible label match | 38 |
| R1 target overlap | 6 |
| Observed and eligible label match outside R1 targets | 32 |
| Observed but no eligible exact label | 103 |
| Eligible exact label but not observed | 3 |
| Neither observed nor eligible exact label | 360 |

Role groups overlap. Exact labels and surfaces are not verified senses,
lemmas, correct options, independent educational approval or automatic
new learning units. No inflection/derivation expansion, no claimed
coverage of a particular textbook edition, no learning outcomes.
Unobserved forms may still be useful general vocabulary.

## Proposed integration contract

1. Preserve an external supplemental source identifier, revision, digest,
   rights evidence, and separate source membership. No fabricated exam
   frequency or source anchors.
2. Build a reusable local, pinned external headword comparison with
   synthetic tests and aggregate-only reports. Compare actual content
   and eligible exact unit labels; keep unlinked and ambiguous results
   explicit. Review lemma, POS and sense before identity linking.
3. For linked eligible items, enrich the same reviewed sense rather than
   duplicate the learning unit or transfer mastery by spelling. For
   unlinked items, maintain a separately reviewed supplemental catalog;
   new learning units and runtime adoption require a distinct contract.
4. For each accepted sense, prefer two natural distinct sentences,
   Persian translations, collocations, reviewed immediate word parts
   when justified, and a separate fresh retrieval/transfer task. No
   wholesale textbook sentence copying; retain per-sentence provenance.
   Do not force derivational analysis or treat inflection as derivation.
5. Keep exam-driven due-first adaptive-v1 unchanged. Explore supplemental
   study as a separate optional stream; no automatic priority weights.
   Evaluate delayed unaided recall and transfer under matched exposures
   before educational claims.

Historical R1/R2 and missing artifact pins remain unchanged. No scheduler,
XP, grading, eligibility, schema, release or #96 changes. The next
implementation is an offline source-neutral overlap audit; no network
access from runtime and no private source data in Git.
