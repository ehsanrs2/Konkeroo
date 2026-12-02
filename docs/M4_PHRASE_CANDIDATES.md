# Private contiguous phrase candidates

Tracking #148, parent #95. Follows merged #147, main
`1b21e6d58f5cc49416d7628a8b4ab66c699ec8a0`. This is a descriptive extraction stage,
not an automatic collocation classifier or a learning priority model.

## Contract

Reuse the pinned surface profile's integrity, transcription, source
identity and option/passage checks. Read the same pinned bytes again
in query-only memory SQLite. Treat each stem, option and passage as
a separate document; never repeat shared passages per question.
Generate overlapping contiguous two-, three- and four-token windows
using the existing surface tokenization. Only spaces and tabs may
separate tokens inside a window. Punctuation, line breaks, digits,
cloze placeholders and other characters break adjacency. This
conservative rule may miss phrases split by formatting, punctuation
or inflection, and noncontiguous constructions. No correction of text,
lemmatization, reconstructed gaps or cross-document windows.

Keep candidate rows only if observed in at least two distinct
documents (not necessarily different exams, questions or independent
language contexts). Record total window counts by length including
excluded windows, distinct observed types, candidate length counts,
and per-candidate occurrence, role, year, document, direct question
and passage counts/ranges. A repeated phrase in one document alone
does not qualify. Nested/overlapping phrases are not independent.
No global stopword filter: formulaic question language and grammatical
expressions remain visible. Frequency is not a measure of collocational
strength or confirmed pedagogical utility. No official-answer labels.

## Actual private run

Input SHA-256 `5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a`.
Integrity check passed and foreign-key check returned no rows. Input
unchanged. Two local runs with the new module were byte-identical.
2,145 source documents (363 stems, 1,720 options, 62 passages).

| Window length | All occurrences | Repeated-document candidates |
| --- | ---: | ---: |
| 2 | 20,402 | 2,377 |
| 3 | 17,231 | 1,062 |
| 4 | 14,516 | 545 |
| Total | 52,149 | 3,984 |

42,307 distinct observed window types before filtering. 1,996 retained
candidates occur in at least two years. No measured classification
precision or recall. The output is private:
`konkeroo_phrase_candidates_private_v1.json` (1,377,776 bytes),
SHA-256 `d50f72e7296fdd7aee040a43e572807d28928f803cd5b7e7c0bc0eec7c4cfaab`.

An additional private assistant-provisional review sampled two distinct
source documents for each of 24 repeated candidates: eight technical
terms, eight logical expressions, six lexical patterns and two exam
templates. No full occurrence adjudication or independent linguistic
validation. Some contexts contain nonstandard source syntax; do not
silently correct or use those contexts as teaching models. The review
is descriptive, pins the profile, and is not read by runtime code.
`konkeroo_phrase_review_private_v1.json` (5,779 bytes),
SHA-256 `00ad9bb3ebba94595a845182f36ffe7260092543900b188cd8517df63480dc4d`.
No private phrase rows or source excerpts in Git.

## Reproduction

```bash
uv run python -m english_exam.m4_phrase_profile \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --output /private/konkeroo_phrase_candidates_private_v1.json
```

Choose a fresh private output path. Sorted UTF-8 JSON, LF, exclusive
creation and mode 0600 on POSIX. Use appropriate private parent/OS
permissions. Discard incomplete files after an I/O failure. Trusted
local inputs only. Synthetic CI tests cover boundaries, overlapping
windows, source checks, shared passages, distinct ranges, deterministic
output, pin rejection and no overwrite. No new dependencies.

Next: thematic evidence from source texts, retaining actual reviewed
phrase categories separately from statistical candidates. Contextual
POS/sense, noncontiguous collocations, support-adjusted association
scores and ranking comparisons remain open. No changes to practice,
review intervals, mastery, XP, database schema, 105 gates, #96 or
D-010. Private catalog continuity smoke remains pending. #95 and #97
remain open.
