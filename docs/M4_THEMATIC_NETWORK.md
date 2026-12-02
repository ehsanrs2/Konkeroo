# Passage-supported thematic vocabulary candidates

Tracking #150, parent #95. Follows merged #149, main
`ee1d21e765e73ba96529a4232e0e19ebdf194802`. First bounded thematic
vocabulary network, not an unsupervised topic model or a teaching policy.

## Contract

The private review names a theme, explicit selected Reading source
passage identities, complementary surface words or contiguous
expressions of up to four tokens, and a provisional review note.
It pins the immutable content snapshot. Reuse the surface profile's
source checks, exact word tokenizer and phrase profiler's adjacency
rules. Each member requires occurrence in at least two distinct
selected Reading passages. This threshold is an engineering choice
for the initial review, not a rule to exclude rare important words.
Count each passage once, independent of linked questions; reject
unknown/duplicate passage references, non-Reading passages, duplicate
theme/member IDs and insufficient support. Themes can overlap.

Per member report exact selected-passage occurrence counts, distinct
passage and year range, and evidence references with counts. The
undirected within-theme edges represent the number of selected
passages in which both surface expressions occur, even if separated
by sentences. Nested expressions can share tokens; edges are not
independent observations, collocations, synonymy or sense assignments.
No ranking, automatic grouping, learner mastery propagation or
new unit creation. Review labels are assistant-provisional, not
independent linguistic judgments. Source transcriptions are not
verified answer keys. Exact form support does not establish one
meaning for every occurrence.

## Actual private run

Verified original snapshot and prior lexical/phrase profile pins.
SQLite integrity passed and foreign-key check returned no rows.
Inspected the 62 passage openings and read the selected 23 Reading
texts, manually selected complementary topic terms, and checked
all member support against the original tokenizer and contiguous
phrase windows. Selected texts are a purposive subset, not a
representative sample of all exam topics. The following aggregate
counts describe the review, not comprehensive topic coverage.

| Theme | Selected passages | Member expressions | Co-occurrence edges |
| --- | ---: | ---: | ---: |
| Software engineering | 6 | 10 | 35 |
| Computer networks | 4 | 9 | 35 |
| Artificial intelligence | 4 | 7 | 20 |
| Information security | 5 | 7 | 17 |
| Computer systems and architecture | 4 | 10 | 42 |
| Total | 23 | 43 | 149 |

40 distinct surface expressions across themes; 43 memberships
because terms may belong to multiple topics. All members occur in
at least two selected passages. No measured classification accuracy
or learning outcome. Both local executions produced byte-identical
JSON; input content digest unchanged. Private files, outside Git:

- konkeroo_thematic_review_private_v1.json (4,383 bytes):
  `2003eb2ff4090c0221e07816d92dc1d3e45cc0be8d8a43e79c704ae9532af6ac`.
- konkeroo_thematic_network_private_v1.json (43,131 bytes):
  `824afce7ea01448099bd9cf94d6ea18d518a4e9a9ef09d90aa787c3ba220477d`.

```bash
uv run python -m english_exam.m4_thematic_profile \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --review /private/konkeroo_thematic_review_private_v1.json \
  --review-sha256 2003eb2ff4090c0221e07816d92dc1d3e45cc0be8d8a43e79c704ae9532af6ac \
  --output /private/konkeroo_thematic_network_private_v1.json
```

Choose actual private inputs and fresh output. Exclusive UTF-8 sorted
JSON with LF, mode 0600 on POSIX; use private parent and appropriate
OS permissions, discard partial files after I/O failure. Trusted
local inputs only. CI synthetic tests cover exact counts, punctuation
boundaries, multiple themes, rejected references, pin mismatch, no
overwrite and no input changes.

Next: compare candidate ranking features in chronological evaluation,
explicitly avoiding leakage from this all-year review; assess
contextual POS/sense and unresolved important forms separately.
Do not require exhaustive thematic review before evaluating a
transparent frequency/range baseline. Future reviewed thematic tasks
need explicit eligible unit mappings, distinct learning evidence and
a delayed recall/transfer evaluation. No changes to practice,
review intervals, mastery, XP, database schema, 105 gates, #96 or
D-010. Private catalog continuity smoke remains pending. #95 and #97
remain open.
