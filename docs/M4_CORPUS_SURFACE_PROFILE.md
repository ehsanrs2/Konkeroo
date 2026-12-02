# Private exam surface-token corpus profile

Tracking #140, parent #95. Follows merged research #139, main
`aabb47f531fc7f38708f5c39ab91e215a46f8398`. First descriptive stage of M4_VOCABULARY_SELECTION_RESEARCH.md.
No ranking, eligibility or scheduler changes.

## Contract

`m4_corpus_profile` reads the exact SHA-256-pinned, checkpointed private
snapshot into query-only in-memory SQLite. It checks integrity, foreign
keys, reviewed question transcription status, exact source identities,
section/passage links and four ordered options per question. Counts
non-cloze stems, all option bodies and original passages. A passage
counts once per (year, passage_id), not once per linked question.
No source directions, translations, AI explanations, corrections or
filled cloze blanks. Identical wording in different source identities
is not automatically deduplicated; no general multi-edition support.
No correct-option or answer-critical designation: transcription review
is not answer verification. Even gated material may appear descriptively;
this profile cannot create or unlock any learning unit.

Surface policy v1: lowercase ASCII letter runs with internal apostrophes
and hyphens; curly right apostrophe normalized to ASCII. Digits and
punctuation are not tokens. No stopword exclusion, stemming, lemmatization,
POS tagging, sense merging, phrase extraction or correction of source
typos. Acronyms, names, fragments and inflections may remain; 4,708 types
does not mean 4,708 independent vocabulary meanings. Inspect tokenizer
limitations before lexical ranking.

Output includes role and year token denominators, counts by surface form,
role and year, distinct-year range, source-document range (each stem,
option or passage is one document), distinct direct question range
(stem/options only) and distinct passage range. Passage-only appearances
are not attributed to every question in a passage. This is range, not
yet a size-adjusted dispersion score. Sparse fields mean zero under
this complete snapshot, not missing-corpus coverage. No source text
or learner data is written to Git.

## Private local run

Both nested handoff archives passed CRC and the extracted snapshot
matched the expected digest; SQLite integrity and foreign-key checks
passed. Actual private input:

- Content SHA-256: `5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a`.
- 15 years (1391–1405), 430 reviewed questions, 1,720 options, 62 passages.
- 24,724 token occurrences, 4,708 distinct surface types.
- 2,450 types occur once; 2,980 types occur in only one year.
  These are overlapping categories, not counts of important words.

| Section / role | Documents | Tokens |
| --- | ---: | ---: |
| Vocabulary stems | 138 | 2,660 |
| Vocabulary options | 552 | 561 |
| Cloze options | 268 | 649 |
| Cloze passages | 15 | 1,292 |
| Reading stems | 225 | 2,367 |
| Reading options | 900 | 5,951 |
| Reading passages | 47 | 11,244 |

Private output: `konkeroo_corpus_surface_profile_private_v1.json`,
1,490,198 bytes, SHA-256
`ffc9e2fc21c33eaf43dc655bf65e53518bd0c47d32f8df66c9e2dc4d067d6c7d`.
Do not commit the lexical rows. Use a fresh private output path:

```bash
uv run python -m english_exam.m4_corpus_profile \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --output /private/konkeroo_corpus_surface_profile_private_v1.json
```

JSON is deterministic, sorted, UTF-8 with LF; exclusive creation
protects existing files. Output mode 0600 on POSIX; use appropriate
private parent and OS permissions. Trusted local snapshot only, not a
malicious-input sandbox. Output may be incomplete on I/O failure;
do not reuse a partial file. CI uses original synthetic source tables,
not private exam material.

Next: classify content/function/discourse/ambiguous forms and build
reviewed lemma/POS/sense links before proposing importance scores.
No automatic ranking from raw frequency. No database changes, no
publication, no change to 105 gates, #96 or D-010. Private catalog
continuity smoke remains pending. #95 and #97 open.
