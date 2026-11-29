# M4 meaning-rubric expansion

Tracking #108, parent #95. Follows merged Interactive Pilot v2 (#107).
Baseline main: `49a2d934e31bd0fe296e224c1ec0e1439f24b908`.

## Private revision and scope

The same immutable content snapshot is used; no content or owner learner
database is modified. The new private catalog contains 55 exact eligible
MEANING_RECALL records (36 labels), including all 24 prior records unchanged
and 31 additions for 24 labels. Coverage increases from 24/555 to 55/555
eligible meaning-recall units (4.3% to 9.9%). All 55 have four authored choices.
The 105 review-required units remain gated, and 797 total units remain eligible
for the private pilot. No final answer, eligibility or scheduler change.

The assistant reviewed the stored prompt, concept gloss, expected feedback,
and linked question stems/options for selected units with empty feedback
caveats. Repeated source-linked labels were prioritized, followed by a
bounded selection of other lexical items. Source options were checked against
their stored question and all four options. Occurrence as a distractor is
not evidence of an official correct answer. The review uses the existing
private snapshot, not a new inspection of the original PDFs.

New records use manually authored aliases and clearly distinct alternative
meanings, with sense-specific review notes. Existing unlisted answers remain
unknown; a valid alternative sense may still be unrecognized. Distractor
difficulty and semantic accuracy have not been independently evaluated.
Review notes are private provenance; they do not add a new learner-facing
explanation field. The CLI already shows the accepted aliases at reveal.
Richer reviewed contextual feedback and wider coverage remain separate tasks.

## Pins and local adoption

| File | SHA-256 |
| --- | --- |
| Content snapshot (unchanged) | `5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a` |
| Private catalog V1 (retain) | `01659e4eee7649671420d94a6eeaad2e3386357eae2003791ae1c351a58a0a75` |
| Private catalog V2 (73,051 bytes) | `62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c` |

The file `konkeroo_m4_rubrics_private_v2.json` is delivered privately,
not stored in Git. Its catalog format remains `meaning-rubrics-v1`; V2 in
the filename denotes a content revision, not a schema upgrade. Keep both
exact catalog files privately to reproduce historical evidence. Use the
command in [Interactive Pilot v2](M4_INTERACTIVE_PILOT_V2.md), replacing only
`--catalog` with the V2 private file path and `--catalog-sha256` with the
new digest. Keep the same existing V2 learner file and learner ID if
continuing an existing session history. No schema migration is necessary.
Never use the original V1 learner file without the existing explicit
migration and backup procedure.

## Append-only audit

`validate_extension(previous, expanded)` compares two catalogs already
validated by `load_catalog`, requires the same snapshot, unique exact
artifact/unit identities, and equality of every previous complete record.
It returns the number of additions. Reordering does not change this audit.
This helper is an explicit append-only batch policy, not a requirement for
future deliberate, separately reviewed corrections. Catalog and rubric
hashes still pin exact evidence; no historical evidence is rewritten.

## Verification

- Rechecked the private transport ZIP/member digests and CRC, SQLite integrity
  and foreign keys. All nine baseline runtime modules and two baseline
  test files matched the merged Git blobs.
- 41 targeted local pytest cases passed on Python 3.13.5: 9 new append-only
  audit cases, 29 prior pilot and 3 prior practice cases. Both changed/new
  Python files match the locally tested Git blob hashes. Whitespace checks
  passed. Ruff is unavailable locally; the environment cannot resolve GitHub
  for a full clone. Full locked Python 3.12 tests, lint and format are CI gates.
- Private pinned-catalog audit: all 24 original records preserved; 31 new
  records. All 55 canonical feedback answers matched; 197 accepted aliases,
  165 known-incorrect aliases and 165 unknown probes checked. Probes include
  explicit negation and contradictory mixed responses.
- On a disposable learner database, preserved one event using catalog V1,
  then appended 55 matched typed and 55 unknown-typed/correct-assisted
  events using catalog V2. All 111 events and evidence rows replayed after
  reopen, with their original catalog digests, and 55 projected unit states.
  Learner isolation, raw-response exclusion, integrity and foreign keys passed.
- Normal V2 CLI subprocess smoke: six completed exercises from the existing
  adaptive queue (five rubric-backed, including two new records, and one
  legacy fallback). Separate process reopened and summarized the same history.
  Both disposable learner databases were removed; all input digests unchanged.

These are engineering checks, not observed learner outcomes or independent
validation of lexical grading. Publication is blocked (D-010); #96 remains
deferred. No source text, private catalog, learner data or actual answers in
this PR. Next scoped implementation: local participation achievements and
flexible goals (#97), preserving the distinction from retention/transfer.
