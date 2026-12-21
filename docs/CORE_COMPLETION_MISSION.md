# Konkeroo core completion mission

Status as of 2026-12-21. Starting revision `290da8511e23669f436dc34a1af371daba0558f0`.
The checkout had a pre-existing change to `source/91.pdf`. Preserve it.

Latest continuation verification was run on branch `codex/core-completion-checkpoint`
at `984073f` (the source change remains untouched). The real-data checkpoint
command below passed again: 535 Tatoeba candidate rows, 62 draft lessons, 43
shortlisted lessons, 40 pending context entries and 14 pending transfer probes;
the disposable continuity run passed. The full suite passed: 1,030 tests in
23.08 seconds. Initially the existing `.venv` interpreter symlink targeted a
missing path under a different checkout. `uv sync --offline --locked` restored
the project environment without changing the lockfile. No repository code
changed during this continuation.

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

The full local suite passed with 1025 tests using Python 3.12 and temporary
fixtures under `/dev/shm`. Ruff lint, Ruff formatting, offline uv lock
validation, and Git whitespace checks passed. The existing Quest documentation
example received Ruff's formatting update.

## Ordered acceptance checks

| Work | Acceptance check | State |
| --- | --- | --- |
| Verify local inputs and legacy path | Pinned artifact joins and disposable real practice across restart | Passed for R1 evidence and rubric V1 to V2 |
| Connect contextual and morphology study to the core | Resolve context, target and source anchors to eligible snapshot units; persist contextual and transfer activity independently | Real pending catalog binding and separate terminal activity persistence passed; eligible scheduling open |
| Evaluate contextual candidate selection | Compare exact lesson-context pairs over a fixed pool with abstention and independent provisional labels; track translation quality separately | Blind 36-pair provisional comparison completed; independent held-out evaluation open |
| Expand and explain curriculum | Cover vocabulary, Cloze, Reading and morphology with source-linked reasons; compare fixed budgets and prevent year leakage | Existing exam practice and shadow evaluation; integrated expansion open |
| Validate scheduler and assessment | Replay existing history; distinguish review workload, unknown responses, delayed recall and transfer; compare deterministic scheduler baselines | Continuity and delayed review reporting passed; broader evaluation open |
| Consolidate pipeline | Discover and reuse valid inputs; build new versioned outputs; run real validation and learning smoke from one local entry point | Checkpoint CLI implemented; generation orchestration open |

## Next implementation step

Build an auditable, lesson-level held-out evaluation set that samples from the
full candidate pool, including candidates abstained by both rankers. Record
sense fit, pedagogical suitability and translation quality as separate fields,
with reviewer identity and evidence provenance; do not promote provisional
content based on the single-assistant sample. Then compare the current fixed-
budget shadow policy over sequential sessions with paired learner histories,
keeping synthetic-response simulation distinct from learner outcomes. Continue
to keep context and transfer outside adaptive scheduling until an explicit
eligible-review content contract and reviewed content are available.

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
  --content "$private_root/corpus/konkeroo_m4_sense_reviewed.sqlite3" \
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
