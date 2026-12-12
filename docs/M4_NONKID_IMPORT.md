# Nonkid private candidate import (R1)

Refs #187. OEWN R1's independent local source audit reported success.
This next stage captures the existing Nonkid CSV without downloading a newer
weekly revision or merging meanings into OEWN.

## Input and output

- Source: `nonkid-simple-definitions-5000-20261208.csv`, outside Git.
- SHA-256: `a53e1d2c9bfdc852730681e574ec163462d5c1ff5a63d89a76ee70ec1f1309fa`.
- Size: 1,380,019 bytes; 5,000 rows, 5,000 unique lookup headwords.
- Revision: content digest, not a publisher release ID.
- Exact retrieval timestamp, ETag and Last-Modified: unknown.
- Output: deterministic UTF-8 JSON, schema `nonkid-private-candidates-v1`,
  exclusively published with mode 0600 under a private directory.

JSON is sufficient for this bounded snapshot; do not extend or modify the
OEWN database. Preserve all seven CSV fields and row order; rank becomes
an integer. Preserve original spelling, POS strings, definitions, examples
and URLs without rewriting. Reject invalid UTF-8, malformed CSV, missing
or extra fields, duplicate lookup headwords, non-contiguous ranks or
unexpected row count. The CLI pins the original bytes. No semantic mapping
or example acceptance is performed by import.

## First real import (owner-reported, 2026-12-12)

PR #198 merged at `0aafbe732a4f3ac66d22332e4c38ad813d023ae2`.
Local CLI reported 5,000 rows and `NONKID_IMPORT_COMPLETE`.

- Output: `artifacts/nonkid-common-5000-r1.json` (outside Git).
- SHA-256: `cc4e563b590d6c2faaf5e6f70299f32e6fa8b63eee143197faf69b8a3b2a9de3`.
- Size: 2,156,671 bytes; permissions: 0600.
- Independent CSV-to-JSON comparison subsequently passed for all 5,000
  rows and all seven fields. Import success is not educational or rights approval.

## Independent audit and descriptive crosswalk (owner-reported, 2026-12-12)

- Output: `artifacts/nonkid-oewn-crosswalk-r1.json` (private).
- SHA-256: `1d6548aa2b1579bdcf4b5995563d31bd334b1112f8a06051acfb71e231d37809`.
- Size: 6,562,946 bytes.
- Audit marker: `NONKID_SOURCE_AUDIT_PASS: 5000 rows, all seven fields`.
- Crosswalk marker: `NONKID_OEWN_R1_CROSSWALK_COMPLETE`.

| Status | Rows |
| --- | ---: |
| HEADWORD_AND_POS_CANDIDATES | 4,900 |
| HEADWORD_MATCH_NO_SUPPORTED_SOURCE_POS | 36 |
| HEADWORD_MATCH_POS_MISMATCH | 14 |
| NO_HEADWORD_MATCH | 50 |

4,917 exact spelling matches and 33 casefold-only matches; 4,950 total
headword matches. 6,741 compatible lexical entries and 24,644 compatible
Sense candidates; 3,955 of 4,900 compatible headwords have multiple
candidate Senses. The remaining 945 are single-candidate rows, not
reviewed semantic equivalences. Exact supported POS labels are noun,
verb, adjective and adverb. Unsupported composite, grammatical and
inflection labels are preserved; their counts are not exclusive word
counts. No candidate Sense was accepted.

Compatible headwords by 1,000-rank bands: 982, 979, 981, 976, 982.
External rank is not exam frequency. OEWN and Nonkid are not independent
semantic corroboration. The log is owner-reported; private files were not
directly inspected in this chat.

## Next: exam evidence and a bounded review batch

Use the pinned Nonkid JSON, crosswalk, OEWN R1 SQLite, reviewed exam
snapshot, lexical profile and 40-lesson contextual R1 bank. Join exact
single-token normalized surface forms only (lowercase, curly apostrophe
conversion), keep unmatched exam types and all Nonkid rows. Preserve
exam frequency/role/year features, external rank and existing R1 target
candidates independently. R1 target match is not mastery.

First review batch only: select up to 12 observed content_candidate
rows with exact-spelling POS-compatible Senses and no existing R1 target
match. Sort by descending exam year coverage, option occurrences and
total occurrences, then spelling and rank for deterministic ties.
This is a provisional review queue, not a curriculum ranking; ambiguous,
logical, function, unclassified and exam-only terms remain in the
evidence table for later review. The 504 list and Tatoeba are not joined
yet. Include all compatible Sense IDs, source definitions/examples,
entry forms/pronunciations, derivation IDs and up to two source excerpts
per exam role. Keep reviewed Sense, Persian meaning and suitability unset.

A standalone local helper `build-lexical-review-r1.py` was prepared
(SHA-256 `44b8f20d62ccc2d2bb01b9d3630dd35be9251514f99d73104d28835be5be749b`).
It passed syntax, synthetic evidence/packet and exclusive output checks,
and source-context query on the pinned exam database available in chat.
The complete private-input run reported success on 2026-12-12; the helper
remains a standalone local script, not part of the repository. Output `artifacts/lexical-review-evidence-r1.json` is private,
exclusive and unreviewed. Do not commit generated content or change
runtime ranking.

## Exam evidence R1 (owner-reported, 2026-12-12)

- Output: `artifacts/lexical-review-evidence-r1.json` (private).
- SHA-256: `f1c189262fc14cc0cd6d22783039a696995f2227809f813d5a9a01143839440c`.
- Size: 3,917,707 bytes; marker `LEXICAL_REVIEW_EVIDENCE_R1_COMPLETE`.
- 4,708 exam surface types: 2,108 Nonkid matches and 2,600 unmatched
  types (12,535 occurrences). These are not counts of distinct lemmas.
- 2,067 observed Nonkid rows have compatible Sense candidates; 41 do
  not. 1,722 have multiple compatible Senses; 1,116 occur in multiple
  exam years. Eight Nonkid rows match existing contextual R1 targets.
- Observed categories: 156 content candidates, 78 ambiguous, 12
  function candidates, 14 logical candidates, 1,848 unclassified.
  Unclassified is not evidence of low pedagogical value.
- First policy-limited review pool: 146 rows; 12 selected.
  This batch is not a representative sample of all exam vocabulary.
- Exam-only and unclassified types remain in evidence for later
  morphology/context analysis. No automatic exclusion or mastery transfer.

Next gate: inspect the actual 12 review packets, not only the summary.
The standalone local helper `export-lexical-review-packets-r1.py`
(SHA-256 `b02286b00a066369fdce11c0600769e88478c77c0d05205561ec86274abf17f9`)
checks the evidence digest, exports only the 12 unreviewed packets and
provenance, and refuses to replace an existing output. Synthetic checks
passed; actual local export is pending. The private export may be shared
in the review chat, not committed to Git. Review source context and
Sense identities, author Persian meanings and contextual study/practice
sentences, record unresolved ambiguity and morphology separately.
No semantic approval is implied by candidate count or POS match.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git pull --ff-only
uv sync --locked --dev
uv run --locked --no-sync python -m english_exam.m4_nonkid_import \
  --source "$HOME/konkeroo-private/sources/nonkid/nonkid-simple-definitions-5000-20261208.csv" \
  --output "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json"
sha256sum "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json"
stat -c '%a %s %n' "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json"
```

The importer refuses to overwrite an existing output. Keep the existing
snapshot unchanged. Do not commit the generated JSON.

## Gates

- Synthetic tests and source-independent CI.
- Real local import and separate comparison of all 5,000 CSV rows with the
  JSON, including original text fields and source rank.
- Source publisher declares CC BY 4.0; retain Nonkid attribution. The
  wordfreq upstream version/configuration is unknown and rank provenance
  requires redistribution review. The output is UNVERIFIED, not an
  approved supplemental sense catalog.
- AI-assisted definitions are reported by Nonkid to be grounded in OEWN.
  These sources do not constitute independent semantic agreement.
- Subsequent headword/POS overlap is descriptive; sense equivalence,
  Persian explanations, context sentences, affix analysis and educational
  approval remain separate. Exam frequency and external rank must remain
  separate features.
- No learner state, scheduler, grading, XP, eligibility or release changes.
