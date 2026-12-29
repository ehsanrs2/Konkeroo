# Konkeroo core completion mission

Status as of 2026-12-28. Starting revision `290da8511e23669f436dc34a1af371daba0558f0`.
The checkout had a pre-existing change to `source/91.pdf`. Preserve it.

See the shared contextual storage checkpoint below for current validation.

## Baseline and decisions

- The examination pipeline preserves layout and source provenance. Editorial and
  knowledge stages carry provisional answers and explanations separately from
  final verification. The local pilot depends on a pinned private SQLite snapshot.
- The V2 pilot already plans due and new units, classifies initial retrieval
  against pinned Persian rubrics, reveals feedback, persists events, and replays
  events to calculate the next review. It separates typed matching, assisted
  recognition, self-ratings, and unknown responses.
- Keep the existing store and scheduler as the compatibility baseline. Keep
  adaptive-v1 as the live priority policy while comparing alternatives on
  comparable data. Preserve unit and snapshot identifiers and review gates.
- Context preview, affix review, OEWN, Nonkid, and sentence ranking provide
  useful evidence. Context and transfer previews are disconnected from learner
  event persistence. The sentence shortlists are provisional and have no
  accepted Persian translations or sense decisions in this checkpoint.
- Private discovery found 168 files before mission outputs, including OEWN,
  Tatoeba, rubric V1/V2, evaluation, contextual rebuild and legacy learner data.
  The rubric V3 file was not found by filename in the private tree. Existing
  learner data is outside integration tests.

## Verified increment

Run from the checkout with the installed environment.

```bash
.venv/bin/python -m english_exam.m4_core_check --compare-review --check-context
```

The check validates pinned R1 artifact, ledger, and profile bytes and the
lesson/profile/candidate joins. It then uses a disposable learner database to
exercise the real V1 to V2 catalog revision. R1 is 656012 bytes, mode 0600,
with 535 candidates across 55 of 57 headwords and 162 shortlisted references
across 43 of 62 lesson drafts. The hash matches the owner pin. The completion
marker is CLI output, while the JSON status is `UNREVIEWED_PRIVATE_CANDIDATES`.
Replay from the three local compressed Tatoeba archives produced a byte-identical
JSON file in the private evaluation directory.

The same check resolves 40 pending authored context entries and 14 pending
transfer probes to the eligible real snapshot. The shared validator checks the
review and sidecar provenance, distinct sentences, target spans and probe
identity. The adapter returns pending evidence for a consumer and is currently
used by the integration check. Automatic scheduling still uses the established
private practice units.

The catalog continuity run found 31 append-only additions. It saved four
events and three evidence records, including two scripted V2 reviews;
reopen, schedule replay, history preservation, learner isolation, SQLite
integrity, and source pins passed. The responses were scripted.

R1's shortlist and the structural shortlist share 61 exact lesson, sentence
ID, and sentence-text keys out of 162 and 285 respectively. The 19 historical
provisional semantic decisions have zero exact overlap with either shortlist.
These data cannot establish semantic precision, translation quality, or a
winning ranker. A matched comparison requires fresh labels over a common pool.

V2 now reports cumulative outcomes for committed repeat reviews with at least
24 hours since the previous committed review of the exact unit. Typed match,
known incorrect, unknown, and ungraded are separate. The 24-hour boundary is a
reporting convention. It does not measure exposures between reviews, establish
mastery or inform the existing scheduler. Scope is one learner and content pin.

## Engineering checks

The full suite passed after this increment: 1,042 tests using Python 3.12.
Ruff lint, Ruff formatting, offline uv lock validation, and Git whitespace
checks passed.

## Ordered acceptance checks

| Work | Acceptance check | State |
| --- | --- | --- |
| Verify local inputs and legacy path | Pinned artifact joins and disposable real practice across restart | Passed for R1 evidence and rubric V1 to V2 |
| Connect contextual and morphology study to the core | Resolve context, target and source anchors to eligible snapshot units; persist contextual and transfer activity independently | Real pending catalog binding and separate terminal activity persistence passed; eligible scheduling open |
| Evaluate contextual candidate selection | Compare exact lesson-context pairs over a fixed pool with abstention and independent provisional labels; track translation quality separately | Deterministic 160-row four-stratum blind packet generated; review and independent evaluation remain open |
| Expand and explain curriculum | Cover vocabulary, Cloze, Reading and morphology with source-linked reasons; compare fixed budgets and prevent year leakage | Source references span all three exam sections; four chronological unit holdouts added with low linked-question denominators; morphology and broader curriculum validation remain open |
| Validate scheduler and assessment | Replay existing history; distinguish review workload, unknown responses, delayed recall and transfer; compare deterministic scheduler baselines | Paired 300-run sequential synthetic shadow replay implemented; assessment and broader scheduler evaluation remain open |
| Consolidate pipeline | Discover and reuse valid inputs; build new versioned outputs; run real validation and learning smoke from one local entry point | Pinned private validation/evaluation orchestration passed twice with output reuse; source-derived artifact generation remains open |
| Diversify new learning activities | Keep due reviews stable and include distinct eligible activity types when possible | Versioned V2 policy implemented; synthetic regressions and real-catalog comparison passed; utility remains unmeasured |

## Full-pool blind context evaluation packet

`m4_context_evaluation` adds a deterministic lesson-level sampling and review
contract over the union of candidates from the two pinned rankers. Candidate
references are checked against the lesson ledger and exact target headword.
Membership strata are `both`, `sense_only`, `structural_only`, and `neither`;
selection membership is written to a separate private key. The review form
requires independent sense-fit, pedagogical-suitability and translation-quality
labels, a reviewer identity, and a rationale. If the source candidate has no
Persian translation, only `not_available` is valid. Validation reports that
labels are structurally valid and does not approve or promote content.

The private run sampled 40 rows per stratum from 609 lesson/sentence pairs:
61 in both shortlists, 101 sense-only, 224 structural-only, and 223 in neither.
It created a 160-row packet and separate membership key in
`$HOME/konkeroo-private/evaluation/core-mission-r1/`, both mode 0600. The
packet has no review labels yet. These counts describe the pool and sample,
not candidate quality or ranker performance. Existing assistant-only reviews
are not used as held-out truth. No semantic, pedagogical, or translation
evaluation result is claimed.

```bash
evaluation_dir="$HOME/konkeroo-private/evaluation/core-mission-r1"
.venv/bin/python -m english_exam.m4_context_evaluation \
  --packet "$evaluation_dir/context-evaluation-blind-v1.json" --per-stratum 40
.venv/bin/python -m english_exam.m4_context_evaluation \
  --validate "$evaluation_dir/context-evaluation-blind-v1.json" \
  "$evaluation_dir/context-evaluation-blind-v1.review.json"
```

The validation command is expected to reject the packet until every row has
separate labels, reviewer identity and rationale. Sampling is deterministic
SHA-256 order within strata, not a random population sample. A subsequent
evaluation must preserve reviewer blinding until labels are locked and should
use independent review if results are used to compare rankers.

## Sequential scheduler shadow replay

`m4_priority_sequential` replays the current `adaptive-v1` and bounded lexical
range shadow policies against the pinned 797-unit catalog. Each scenario/seed
uses the same initial history for both policies, 30 sessions, due limit 20,
and new limit 10. The three initial-history scenarios are empty, sparse due,
and overdue backlog. Every selected item receives fixed synthetic `good`
feedback. The private report contains 300 paired runs, pin identities, coverage,
selected due/new counts and due backlog summaries; it is mode 0600. It is not a
learner outcome and does not change the live scheduler.

The 100-seed replay found equal due-review and new-item totals in the empty and
overdue scenarios; the shadow selected two more feature-mapped new units in
each empty-history pair. In sparse-due pairs, average selected due count
differed by 0.02 and mean due backlog by -0.0873; in overdue pairs, due count
was equal and mean due backlog differed by -0.0453. In these scenarios the
range ordering has little effect after due reviews dominate; these proxies do
not establish educational utility. The current report is mode 0600, 284370
bytes, SHA-256
`5bc2c5ca00559ea7aecdeb923df563548f7446c64a5ef410302fa59154b677a1`.

Reproduce to a new private output path (the CLI refuses to overwrite):

```bash
evaluation_dir="$HOME/konkeroo-private/evaluation/core-mission-r1"
.venv/bin/python -m english_exam.m4_priority_sequential \
  --output "$evaluation_dir/sequential-shadow-v3.json" --sessions 30 --seeds 100
```

## Private core pipeline entry point

`m4_core_pipeline` verifies the pinned exam/knowledge, rubric and lexical-profile
inputs, runs the private checkpoint with context joins and the disposable V1 to
V2 learner continuity check, then creates or byte-reuses the blind packet, the
paired sequential shadow report, exact per-unit exam evidence profile, and
chronological unit-priority benchmark. It checks the profiles against the
complete eligible learner catalog. It writes
a versioned digest report and uses mode 0700 for the output directory and 0600
for files. A conflicting version is preserved and a new filename is selected.
This consolidates the private validation and evaluation stages; it does not
regenerate the pinned source-derived catalogs.

```bash
.venv/bin/python -m english_exam.m4_core_pipeline
```

The real private run passed repeatedly. It reused the byte-identical 160-row
blind packet, separate membership key, 300-pair scheduler report and exam
evidence profile. The profile covers 797 exact eligible revisions; 571 have
572 source-question links across Vocabulary, Cloze and Reading. Each linked
question retains year, section, source kind and question-transcription review
state. The profile contains no question stem, option or answer text. The run
report stores aggregate validation evidence and output hashes, not private
sentence content.
Latest report: `core-pipeline-run-v1-r4.json`, mode 0600, SHA-256
`cebeb92d4dca126c93b3fcd7d36071ce7ab6ba0a284e9dda04313ac15cb06446`.

## Source-linked learner selection reasons

`m4_unit_exam_evidence` joins eligible learning-unit concept identities to
`SOURCE_ANCHORED_CONCEPT` question links using the exact knowledge artifact
digest and concept ID. It omits authored guidance and does not infer a link
from a matching word string. The optional `m4_pilot_v2 --exam-profile PATH
--exam-profile-sha256 DIGEST` input is checked against every eligible unit
revision, the content snapshot and review/audit pins. For each new item the
pilot can show linked question IDs, sections, years and any pending
transcription-review count. It shows no exam text. These are provenance reasons;
they do not independently establish pedagogical value or change queue order.
The current profile digest is
`3a76fcf938b2de09849f8e5baa558eeab73dc405d6026ea7cad6ac14e64e6f6f`.

A real disposable V2 session consumed this profile alongside the existing
lexical profile, selected one new unit, displayed its linked vocabulary
question, and persisted one event. The disposable SQLite database passed
integrity checks and had mode 0600. The event and database were not the owner's
learner history.

New learner databases are now created with mode 0600. Existing learner database
files are tightened to 0600 when opened; their contents and schema are not
changed by this permission adjustment. A regression test covers creation and
reopen.

## Chronological unit-level curriculum comparison

`m4_unit_priority_benchmark` adds four retrospective held-out years (1402 to
1405), with all rank signals restricted to years strictly before each test
year. The candidate pool is restricted to units with prior source-question or
exact surface evidence. At equal budgets it compares a source-anchor count
baseline with lexical year-range and occurrence ranking, then applies the
existing queue's duplicate-cluster and duplicate-prompt rules. Held-out
question links remain outcome labels, with transcription review states
reported separately. The source-anchor baseline is not adaptive-v1.

The private run has 797 eligible revisions and a training-supported pool of
507 to 567 per year. Only 6 or 7 distinct held-out questions per year have an
eligible source-concept link; the candidate ceiling is 5, 5, 5 and 6 for 1402,
1403, 1404 and 1405. The source-anchor count baseline selected zero linked
questions at budgets through 250 in all four years. Lexical range selected 1
linked question in 1402 at budget 10, 0 in 1403 at budget 10, 1 in 1404 at
budget 10, and 0 in 1405 at budget 10; at budget 250 it covered 1, 3, 3 and 4
respectively. These small project-inspected retrospective targets are too
limited to establish a winning curriculum policy. The report is private,
aggregate-only, mode 0600, SHA-256
`eb89c3bab441d9bc742c286256e9b534654485087214b8a467f4512e133919d3`.

The pipeline reuses this report when its exact bytes and input pins match. Do
not tune a policy on these years and then report the same years as independent
evidence. The next comparison needs more source-linked coverage and a genuinely
separate future corpus before it can support prospective claims.

## Next implementation step

An independent reviewer is needed to label the blind context packet; the
owner can provide that review or delegate it. Before any ranker comparison,
lock labels and calculate reviewer agreement separately for sense fit,
pedagogical suitability and translation quality. Continue the pipeline to
incremental source-derived catalog generation and add assessments for Cloze,
Reading, semantic discrimination and transfer. Keep provisional context and
transfer out of adaptive scheduling until an explicit eligible-review content
contract and reviewed content are available.

## Source backed session reasons

Repository validator reproduction of the private unit profile succeeded. The
private output digest equals the manifest pin
`f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7`.
The corresponding lexical input also matches its pinned digest. Across the
797 eligible units, 513 have exact, mechanically linked surface features.
The other units retain their documented null reason.

The V2 terminal pilot accepts this profile as an optional input. It checks
the profile digest and snapshot, review and audit revisions before showing
new material. For a matched unit it explains the exact surface occurrence
count and number of exam years represented. For an unmatched unit it states
that lexical evidence is unavailable and identifies the existing queue as its
selection source. These are selection reasons, not claims about semantic
importance. The current adaptive queue remains the source of selection and
due order is unchanged.

A private disposable-catalog probe resolved all 797 eligible units and found
10 of 10 baseline new selections among the 513 feature-matched units at the
chosen fixed time and quota. A synthetic pilot test checks that matched
surface evidence appears with the selected new unit. A full held-out utility
evaluation remains open.

Publication, legal review, production Android, and efficacy studies are outside
this mission.

## Context pilot and matched review checkpoint

The private terminal context pilot uses the same pinned practice snapshot and
eligible unit catalog as the exam pilot. It presents an authored study
sentence, a distinct contextual recall sentence, and an optional morphology
probe using a different word. The meaning and feedback require an explicit
reveal. Skipped and interrupted activities produce no evidence. A completed
recall remains recorded if the learner exits during transfer.

The context database records the learner, exact exam unit, snapshot, bank,
follow-up and (for transfer) sidecar digests, activity, self-assessment and
UTC time. New files use mode 0600. It accepts only its own database schema
and does not open the normal learner history. The context lessons and
outcomes are provisional. They are outside due review, XP, mastery
calculations and automatic grading.

Run the private pilot with the pinned local R1 input files. Omit
`--lesson 2` to list lessons and load the persisted activity totals.

```bash
private_root="$HOME/konkeroo-private"
context_dir="$private_root/contextual"
.venv/bin/python -m english_exam.m4_context_pilot \
  --content "$private_root/konkeroo_m4_sense_reviewed.sqlite3" \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --bank "$context_dir/konkeroo_context_lesson_bank_private_rebuild_r1.json" \
  --bank-sha256 aa7855a83eee4021c99a31f1144603f81c242a7acb874808a56c011d90892808 \
  --followup "$context_dir/konkeroo_context_followup_private_rebuild_r1.json" \
  --followup-sha256 df3d051b3405acff097953ef315e07150ebf976736ba5d3e14607ee5bdb4c4f5 \
  --transfer "$context_dir/konkeroo_context_transfer_private_rebuild_r1.json" \
  --transfer-sha256 b404e9f72254e418ecf5a1c3d9dd55b42f8cb1de370ddf625142ccd227142edb \
  --evidence-db "$private_root/context-pilot-v1.sqlite3" --learner-id local --lesson 2
```

A scripted real CLI run on lesson 2 stored one `partial` recall and one
`recalled` transfer and reported each after reopening in a new process.
The disposable SQLite database passed integrity checking. No owner learner
database was used. Synthetic CLI tests cover reveal order, interruption,
reopen, file permissions and foreign-database rejection.

`m4_context_sample` draws a deterministic blind packet from the intersection
and the two differences between the pinned sense and structural shortlists.
It keys rows by lesson, exact sentence text and sentence ID, then withholds
ranker membership until review. The private R1 evaluation directory contains
the 36-row packet and its digest-bound assistant review. Both use mode 0600.

| Shortlist membership | Pairs | Target sense fit | Competing sense | Uncertain | Promising for teaching |
| --- | ---: | ---: | ---: | ---: | ---: |
| Shared | 12 | 12 | 0 | 0 | 9 |
| Sense only | 12 | 12 | 0 | 0 | 9 |
| Structural only | 12 | 8 | 3 | 1 | 5 |

The counts describe the selected rows. One assistant reviewed the data,
translation was absent, and the sample excludes candidates outside both
shortlists. These results cannot estimate recall or population precision.
No labels authorize content promotion. Test the next ranking change on new
lesson-level holdouts, including candidates from neither shortlist and
explicit translation-quality evidence. Carry eligible contextual activities
into session planning only after the content status permits it.

## Versioned activity interleaving checkpoint (2026-12-26)

V2 uses `adaptive-v1-activity-diversity-v1` by default. `adaptive-v1` remains
available through `--no-interleave-activity-types`. Due review ordering and
backlog behavior are unchanged. When the due backlog fits the quota, the first
pass favors distinct activity types and concept clusters; a second pass fills
remaining slots in priority order. Sessions print the queue policy version.

Focused regressions passed (68 tests). On the pinned 797-unit catalog with an
empty disposable learner history, due limit 0, and new limit 10, baseline
selected ten `MEANING_RECALL` vocabulary units. The diversified policy kept the
same first unit and selected five activity types across five curriculum kinds.
This verifies coverage behavior only, not learner benefit or suitability.
The full suite passed (1,045 tests). Ruff check and format check, offline
`uv lock --check`, and `git diff --check` passed. The private core pipeline
returned `PRIVATE_CHECKPOINT_PASSED`, reusing the pinned blind packet,
sequential shadow report, 797-unit exam profile and four-year chronological
benchmark. No owner learner database was opened.

Next: inspect the context pilot and shared learner event contracts, then
integrate eligible contextual activities with explicit evidence typing and
without silently transferring existing unit mastery. Independent blind
candidate review and source-derived artifact generation also remain open.

## Shared contextual storage

The context pilot supports the shared V2 pilot learner file using schema 3.
In the command above replace the final --evidence-db line with

```bash
  --learner-db "$private_root/shared-practice.sqlite3" \
  --catalog "$private_root/rubrics/konkeroo_m4_rubrics_private_v2.json" \
  --catalog-sha256 62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c \
  --learner-id local --lesson 2
```

Use the same learner file and ID for m4_pilot_v2. For schema 1 or 2 close
clients and verify a restorable backup before passing --allow-migration once.
Older clients cannot write schema 3. Standalone context histories remain
available with --evidence-db and are never imported automatically.

The context CLI checks sidecar bytes and lesson bindings before opening shared
storage. EvidenceEventStore.contextual_history returns ContextRecord rows by
learner and snapshot. The context pilot filters totals by resource revisions.
The V2 summary counts self-assessments across revisions. They confer no
scheduler credit. Gallery migration operates on a disposable copy only.

A scripted private lesson 2 saved partial recall and recalled transfer across
reopen with zero scheduler events. No owner database was used. The full run
passed 1047 tests with one missing fixture file failure. After fixture repair
the failed test passed separately. Ruff, lock and whitespace checks passed.

Next add the shared lesson round trip to m4_core_check using a disposable
database with pre-existing retrieval evidence and compare replay before
and after. Pending content stays outside automatic scheduling. Independent
context evaluation and generation from source inputs remain open.

## Phase II checkpoint — 2026-12-26

- COMPLETE — Shared storage round trip on pinned private material. Run
  `python -m english_exam.m4_core_pipeline` in the project environment.
  The disposable run migrated schema 1 with permission, seeded a retrieval,
  saved partial contextual recall and recalled transfer through the context
  CLI, compared replay and due state, then completed a due V2 review.
  Reopening recovered two retrieval and two contextual records. Integrity,
  mode 0600 and second-learner isolation passed. A schema 2 migration
  collision regression checks rollback and retry with existing history.
- COMPLETE — Revision isolation regression. A second synthetic SQLite
  snapshot with identical unit IDs saw no prior retrieval or context rows.
  A new contextual judgment remained invisible on reopening the first snapshot.
  The real round trip also checks resource pins.
- PARTIAL — Curriculum generation. The pipeline joined 797 eligible units
  to lexical metadata, rubric availability and 572 source links across
  571 units. Pass its private-curriculum-v1.json to m4_pilot_v2 using
  --exam-profile and its reported digest via --exam-profile-sha256.
  A scripted real session displayed source and lexical evidence and saved
  a review. Repeated generation reused identical bytes. Backfill of missing
  upstream inputs and contextual lesson bindings in the catalog remain open.
- PARTIAL — Blind evaluation. The original 160 pairs and separate key
  matched regenerated bytes. The first ten in packet order have provisional
  Codex labels in core-mission-r1/assistant-blind-batch-001.json. No
  translations were present in this subset. Continue at index 10. Run
  `python -m english_exam.m4_context_evaluation --validate-batches PACKET BATCH ...`.
  Each batch uses the packet version, scope assistant_provisional and
  packet_digest (SHA-256 of sorted-key UTF-8 JSON with ensure_ascii=False
  and default separators). Rows add yes/no/uncertain judgments for
  pos_compatible, natural, useful_context, morphology_relevant and ambiguous
  plus low/medium/high confidence to the existing labels. Keep membership
  hidden until all judgments are locked. No ranking claims or approvals.
- BLOCKED — Independent semantic validation awaits independent labels.
- PARTIAL — Adaptive learning and analytics. The private run included 300
  paired simulations. Pending lessons and probes still have no scheduling
  credit. Objective comprehension and transfer integration remain open.
- NOT_STARTED — Locked full-packet comparison across selection methods.
- DEFERRED_OUT_OF_SCOPE — Release, legal review, production Android and
  human efficacy studies.

Local full suite passed 1,052 tests. Ruff lint and format, offline lock
validation and Git whitespace checks passed. Private report was
core-pipeline-run-v1-r5.json. No owner learner file was used.

Next bind the validated private bank, follow-up and probe revisions to
curriculum unit keys as preview-only activities. Reject mismatched pins and
test that adding a preview leaves the eligible queue unchanged.

## Phase III checkpoint — 2026-12-26

### Run locally

Run `python -m english_exam.m4_core_pipeline` in the project environment.
The pinned R1 inputs produce private-curriculum-v3.json with digest
`f32adf1b37d1537bf51f01d068c0ee221dbfb70ddade86a4609e97f003b394f4`.
Use the following for this revision only. The temporary directory can be
reused across invocations of the Python command for restart testing.

```sh
root="$HOME/konkeroo-private"
work=$(mktemp -d)
python -m english_exam.m4_pilot_v2 \
  --content "$root/konkeroo_m4_sense_reviewed.sqlite3" \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --catalog "$root/rubrics/konkeroo_m4_rubrics_private_v2.json" \
  --catalog-sha256 62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c \
  --exam-profile "$root/evaluation/core-pipeline/private-curriculum-v3.json" \
  --exam-profile-sha256 f32adf1b37d1537bf51f01d068c0ee221dbfb70ddade86a4609e97f003b394f4 \
  --learner-db "$work/demo.db" --learner-id demo --new-limit 1 \
  --exam-practice --preview-dir "$root/contextual"
```

### Acceptance evidence

- COMPLETE — Private preview bindings. The 797 scheduled units retain
  their gates. The 40 pending lessons and 14 probes resolve by exact unit,
  snapshot and sidecar hashes. Typed Persian comparison only reports
  normalized wording agreement. The optional base and affix check uses
  supplied analyses. Only recall and transfer self-reports persist.
- COMPLETE — Private recognition workflow. The snapshot yields 39 Cloze,
  125 Reading and 83 Vocabulary questions with owner-confirmed transcription,
  single key agreement, no recorded caveat and provisional explanation.
  The other 183 are excluded. Explicit --exam-practice adds a separate
  exam_recognition_v1 table on first response in schema 3. Matches,
  mismatches and unknowns stay outside recall replay. A missed or skipped
  question becomes preferred after 24 hours within its section. This is
  an experimental delay. The scheduling algorithm for reviews is unchanged.
- COMPLETE — Integration checkpoint. Private report core-pipeline-run-v1-r10.json
  reused V3 and checked unchanged replay and queue with a due item across
  interrupted and completed previews and three recognition attempts.
  Separate CLI processes recovered Cloze history during Reading practice.
  A scripted clock test restored a due review and saved transfer separately.
  All learner files were disposable. Local suite passed 1,059 tests including
  migration, revision, duplicate prompt and replay regressions. Ruff lint,
  formatting, offline lock and whitespace checks passed.
- COMPLETE — Provisional English evaluation. All 160 rows in four private
  batches were digest-locked before comparison. The pipeline verifies the
  lock against the regenerated packet and uses the regenerated key.
  Each shortlist sample contains 40 shared pairs and 40 exclusive pairs.
  Sense and structural samples respectively had 78 and 71 fits, two
  abstentions each and 43 and 42 usable pairs. Usability requires sense,
  POS, naturalness, useful context, suitable pedagogy and no ambiguity.
  Weighting stratum rates by candidate counts gives estimated fit of
  96.9% and 82.3% and usability of 49.1% and 41.1% within the respective
  shortlist pools of 162 and 285. These estimates assume representative
  hash samples. The samples overlap and examples can share lessons.
  No claim of independent accuracy or efficacy follows. Keep this packet
  out of future independent tests and avoid promotion from sense fit alone.
- BLOCKED — Independent review and candidate translation evaluation.
  No independent labels or candidate translations were available here.
- PARTIAL — Session planning relaxes activity diversity before repeating
  clusters in version 2 of the interleaving policy. The fixture now yields
  three distinct clusters instead of two at budget three. Broader workload
  comparisons, prerequisites and time budgeting remain open.
- PARTIAL — Source generation uses the pinned database and existing
  sidecars. Missing upstream artifacts still need rebuild orchestration.
  Dedicated collocation and family transformation assessments remain open.
- NOT_STARTED — Promotion from a separately reviewed contextual revision.
  Next implement a revision-bound review record covering sentence, target
  sense, translation, activity rubric and reviewer provenance. Test stale
  and conflicting decisions and require explicit opt-in before scheduling.
  Keep all current pending records excluded.
- DEFERRED_OUT_OF_SCOPE — Release, legal investigation, Android production
  and human efficacy studies.

### Follow-up — explicit private contextual decisions

- COMPLETE — Software contract for opt-in reviewed recall. With a V3
  curriculum and --preview-dir, add --context-review FILE and
  --context-review-sha256 DIGEST to replace previews with one contextual
  slot after due work and before new units. Use only a digest obtained
  directly from the owner. The hash checks integrity and cannot authenticate
  a reviewer on its own.
- The JSON object requires version context-practice-decisions-v1,
  snapshot_sha256, resources copied from the bound previews manifest and
  decisions. Each decision names artifact_sha256, unit_id, role owner,
  reviewer, reviewed_at, rationale and decision hold or allow_private.
  Allowing an item requires sense_checked, examples_checked,
  translations_checked and rubric_checked all true, arrays accepted and
  known_incorrect and rubric_sha256 from AnswerRubric.sha256 for those
  exact aliases and unit. Only the original pinned examples are in scope.
  An amended translation requires a new resource revision.
- Attempt outcomes in reviewed_context_v1 are scoped to the decision
  revision. Experimental repeats wait three days for matches and one
  day otherwise. A delayed attempt hides the study material. No credit
  propagates to other units, preview history or transfer.
- BLOCKED — No real owner decision file was supplied. No pending lesson
  was promoted. Synthetic tests covered holds, conflicts, changed aliases,
  role checks, interruption, normalized matches, reviewed mismatches,
  abstention, unknown paraphrases and revision isolation. The complete
  local suite passed 1,060 tests. Private report r10 was reproduced.
- PARTIAL — Next add explicit word-family transformation prompts using
  pinned reviewed morphology steps and a separately recorded form outcome.
  Reject ambiguous bases and prevent a practiced form from being counted
  as unseen transfer. Keep component reasoning separate from spelling.

## Phase IV — word-family practice

- COMPLETE — The pipeline emits private-curriculum-v4.json with SHA-256
  `fefa374649b601dc2fd0175b6b56e5efc1b9eb8cac05ce9bb6c3eaadafbec021`.
  Use the Phase III demo with this filename and digest, keep --preview-dir
  and replace --exam-practice with --family-practice. Use --new-limit 0
  for just reviews and optional morphology. V1–V3 remain readable.
- COMPLETE — Choose :form for masked production and affix identification
  or :infer for contextual inference. One optional slot replaces the
  preview. It cannot run alongside owner-reviewed mode. All 25 pinned
  analyses (including four spelling changes) bind, 15 unresolved steps
  stay excluded. The 14 probes retain provisional status.
  Reference mismatches say nothing about other possible completions.
  The experimental form policy waits a day, favors previous mismatches
  and unknowns, then fresh items, preferring a different base on ties.
- COMPLETE — The additive family_preview_v1 table separates form and
  affix matches, inference self-reports and exposure. Scope attempts by
  learner, snapshot and revision. Carry hashed exposure across revisions
  for that learner. Record exposure before display, including interrupted
  prompts. No raw answers, scheduled credit or mastery propagation.
- PARTIAL — Previous completed contextual probes and tokens displayed
  in family practice suppress repeated inference. Other clients and
  earlier exposures are incompletely observed. No unseen-transfer claim.
  Affix identification does not establish semantic reasoning.
- COMPLETE — Local 1,061 tests, Ruff lint and format, offline lock and
  whitespace checks passed. Private report r12 reproduced V4, exercised
  both modes and compared queue and replay with baseline. Separate CLI
  processes used the same disposable file. Owner data stayed untouched.
- BLOCKED — Independent review remains outstanding.
- NOT_STARTED — Next instrument exposure to probe targets in ordinary
  exam and retrieval displays, test interruptions across clients, then
  add source-linked collocation prompts and time-budget simulations.

## Phase V — private stabilization checkpoint

Use the Phase III demo with private-curriculum-v5.json and digest
`4568d3566eed6ef21111da3acd735ca84d15c297e2bea74270b383074ca2bfe2`.
Add --study-seconds 600 --phrase-practice --family-practice while keeping
--preview-dir and --exam-practice. Omit --family-practice for contextual
lessons. Choose :phrase for completion. Time is an estimate, never a timer.
The scheduler retains due order. The budget admits a prefix and defers
optional work when due reviews overflow. Costs are experimental.

Review evaluation/core-pipeline/context-owner-review-v1.json under the
private root. Each card includes original sentences, proposed changes,
source identity, proposed single-answer rubric and any transfer prompt.
No decisions are prefilled. The authored lesson contexts support phrase
practice. The exam anchor supports the target, not necessarily the phrase.
The blind Tatoeba evaluation remains separate from these authored cards.

### Acceptance matrix

| Requirement | Status | Implementation and test evidence | Private evidence and completion condition |
|---|---|---|---|
| Source knowledge, uncertainty and provenance | PARTIAL | m4_unit_exam_evidence and m4_exam_activity, key and restart tests | 247 agreement questions, resolve or explicitly exclude remaining conflicts for expansion |
| Lexical, thematic and contextual identities | PARTIAL | m4_context_catalog pin and binding tests | 40 authored lessons, complete sense and theme links for additional units |
| Curriculum selection | PARTIAL | m4_adaptive diversity regressions and chronological benchmark | 797 eligible units, improve held-out coverage and prerequisite evaluation |
| Context quality | PARTIAL | m4_context_evaluation locked comparison | 160 provisional judgments, obtain translations and fresh independent sample |
| Independent validation | BLOCKED | No independent labels available | Obtain independent judgments for new sample |
| Owner eligibility | BLOCKED | m4_reviewed_context synthetic decisions only | Owner-pinned decisions required for reviewed activation |
| Word families and transfer | PARTIAL | m4_family and interruption regression | 25 forms and 14 probes, add semantic component rubric and broader exposure coverage |
| Multiword learning | PARTIAL | m4_session_tools and phrase isolation test | Three explicit provisional patterns, expand usage contrasts and distinct transfer contexts |
| Persistent learner state and replay | COMPLETE | m4_evidence migration rollback and revision tests | Disposable private round trip and integrity check passed |
| Exposure | PARTIAL | display_v1 before rendering, interrupted Reading suppresses inference in restart test | Shared V2 and shared context clients covered. Standalone, historical and external exposure unknown. First word occurrence retained per learner across snapshots. No unseen claims |
| Scheduling and workload | PARTIAL | budget prefix test and m4_scheduler replay | Nine simulations over real unit types, simulated backlog. At 600 seconds with five due, 11 of 15 fit at 570 estimated seconds. Calibrate durations and evaluate prerequisites |
| Assessment and knowledge projections | PARTIAL | V2 separate outcome counts and delayed recall tests | Exam, phrase and family outcomes persisted, add confidence calibration and sense-level longitudinal reports |
| Incremental processing | PARTIAL | m4_core_pipeline private output reuse and m4_context_dependencies pinned rebuilds | V5 and owner package generated; missing rebuildable contextual artifacts restore byte-identically, while authored sidecars fail closed |
| End-to-end local workflow | COMPLETE | V2 CLI and pipeline projection checks | Separate disposable processes exercised Reading then Cloze, both with phrase practice and alternating form and inference |
| Application interface | PARTIAL | m4_client_contracts versioned session/content/assessment/feedback/progress/catalog contracts and CatalogAdapter; CLI regression | Client transitions, reveal, stale revision, restart and read-only catalog metadata tested; cross-activity client catalog (context/exam/phrase/family) remains open |
| Release, Android production and efficacy studies | DEFERRED_OUT_OF_SCOPE | Outside private pilot | Separate scope required |

The dependency registry now reconstructs missing rebuildable contextual artifacts from
pinned inputs, compares canonical output bytes to the published digest, preserves
historical revisions with exclusive 0600 writes, and fails closed for missing or
mismatched source pins and missing authored sidecars. Its schema explicitly classifies
immutable, authored and derived inputs, rejects duplicate/unsafe declarations and
cycles, and reports category counts plus a passed cycle check. An interruption
recovery test confirms already committed historical output is reusable while pending
artifacts remain absent until a successful rerun. A disposable copy of the private
root reconstructed the affix profile and context bank while preserving the authored
follow-up and transfer sidecars; the real private root was not modified.

Local validation passed 1,092 tests (739 M4 and 353 non-M4), Ruff lint and format,
offline lock and whitespace checks. Private report r14 reused the pinned V5
curriculum.

## Stable client contract increment

`m4_client_contracts` adds a versioned, JSON-serializable request/session layer
independent of terminal I/O. Contracts cover revision pins, planned items, prompt
content, reviewed choices, revealed feedback, assessment evidence and progress.
The client supports typed/mental/abstained attempts, choices, reveal, idempotent
submission, abort and restart; an unsubmitted raw response is discarded across
restart. Stale content, catalog or curriculum mapping revisions fail closed with
`StaleRevisionError`, and unknown contract versions are rejected. The existing
V2 CLI and legacy session path remain unchanged. Focused tests passed (58
including V2 regressions); the full M4 suite passed 739 tests.

`CatalogAdapter` adds a read-only, terminal-independent view over the pinned
eligible curriculum: a serializable `CatalogContract` with activity types and
per-unit identity, concept kind, source count, prompt digest and rubric/choice
availability, without exposing prompt text or answers. Session start/resume
through the adapter re-checks revision pins. A disposable private-store check
exposed 797 eligible units across five activity types with 55 rubric/choice
units, without prompt or answer text in the serialized contract. The same
disposable store ran a real client cycle through the adapter: open item, typed
attempt, four reviewed choices, reveal, idempotent submit, conflicting
resubmission rejection, restart to the next item, and the `again` review due at
exactly 600 seconds. `m4_core_pipeline` now runs this client contract check as
part of its private validation report. A disposable-output pipeline run passed
(`PRIVATE_CHECKPOINT_PASSED`) with 797 catalog units, 55 rubric/choice units,
40 context bindings, 247 exam questions, 25 family forms, 3 phrases, 14 probes
and an unchanged scheduled queue. The pipeline client check also exercises
interruption recovery, stale-revision rejection and an unreviewed legacy unit
flow on the real eligible snapshot. The real private root and learner histories were not
modified. This is an incremental R7 contract; cross-activity client catalogs
(contextual, exam, phrase, family) remain open.
