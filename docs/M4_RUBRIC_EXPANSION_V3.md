# M4 private meaning-rubric expansion, revision V3

Tracking #134, parent #95. Follows merged #133; main
`b2162db08bea6776a316cb882373a1f420fd9d0c`.
This resumes the bounded educational review in M4_RUBRIC_EXPANSION.md.

## Scope and provenance

The immutable private sense-reviewed content snapshot and 55 previous
complete rubric records are unchanged. Add 34 exact eligible
MEANING_RECALL records for 27 additional lexical labels. Total:
89 records for 63 labels, 89/555 eligible meaning-recall units (16.0%,
previously 9.9%). All 89 have four explicitly authored choices.
The 797 eligible units and 105 review-required units are unchanged.

Prioritize repeated labels and bounded lexical contrasts. The assistant
inspected selected stored prompts, educational glosses, feedback,
empty caveats and linked question stems/options or relevant passages.
Some source anchors are options or inferential passage links; these
do not establish an official correct answer. This uses the existing
snapshot, not a new inspection of exam PDFs. Exact cue-specific aliases
and clearly distinct Persian alternative meanings were authored.
Unlisted responses stay unknown; no semantic similarity or automatic
alias expansion. The demo feedback motivated coverage review, not
an inference that a response to one cue is valid for a different cue.
No change to the synthetic demo catalog.

## Private files

| Input | SHA-256 |
| --- | --- |
| Content snapshot (unchanged) | `5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a` |
| Catalog V2 (retain, 73,051 bytes) | `62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c` |
| Catalog V3 (115,725 bytes) | `06ac9a59916bb797d9ed04f83db401c6a03ccb2c1c63e14a99f1b30232bb37cb` |

`konkeroo_m4_rubrics_private_v3.json` is delivered privately, never
tracked in Git. V3 denotes content revision; the catalog format stays
meaning-rubrics-v1 and status ASSISTANT_PROVISIONAL. Retain V1 and V2
with their exact historical pins. No existing learner history is
rewritten or migration required. Use the existing pinned V2 practice
and gallery commands with the V3 catalog path and digest substituted
for V2, retaining the exact same content and other pins. Close other
clients and keep private backups.

## Reproducible local validation

Use the new aggregate-only audit entry point with private paths and
trusted expected digests (replace the paths below):

```bash
uv run python -m english_exam.m4_rubric_audit \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --previous /private/konkeroo_m4_rubrics_private_v2.json \
  --previous-sha256 62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c \
  --expanded /private/konkeroo_m4_rubrics_private_v3.json \
  --expanded-sha256 06ac9a59916bb797d9ed04f83db401c6a03ccb2c1c63e14a99f1b30232bb37cb
```

Expected aggregate: previous=55, expanded=89, added=34.
The command uses load_catalog twice and validate_extension; it does not
write inputs, read learner history or print private answers or paths.
Validation is structural, not proof of semantic correctness.

## Verification performed on private data

- Outer handoff ZIP and previous catalog hashes matched retained pins;
  ZIP CRC checks passed for outer and inner ZIPs, content digest matched,
  SQLite integrity check passed and foreign-key check returned zero rows.
- Local copies of the actual merged m4_assessment.py and m4_rubrics.py
  matched Git blobs a36e296c93c1a01f001ff951d7fad9a5e943b6be and
  b5fcf236f1952a2c94f60c8a9e4bd86e4acc1593.
- Using those exact modules, both catalogs loaded successfully,
  validate_extension returned 34, all 89 expected answers matched,
  323 explicit accepted aliases and 267 known-incorrect aliases behaved
  as declared, and 267 negation/mixed/unrecognized probes stayed unknown.
  All 89 typed reveal paths and 89 unknown-typed/correct-assisted
  RetrievalSession paths passed. Content and both catalog hashes were
  unchanged. No real learner file was used; this stage did not run
  a private persistence/reopen or full CLI practice smoke test.
- CI tests of the new audit command use only original synthetic fixtures:
  successful append-only extension, changed/removed record and wrong
  pin rejection, privacy-safe output and unchanged inputs.

No independent human semantic grading, distractor difficulty evaluation,
or delayed retention/transfer evidence is claimed. #96 remains deferred;
D-010 unchanged, #95 and #97 open. No source or private answer content,
catalog bytes, learner records, eligibility changes, scheduler changes
or XP changes in Git.
