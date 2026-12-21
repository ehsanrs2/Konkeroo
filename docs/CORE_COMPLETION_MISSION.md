# Konkeroo core completion mission

Status as of 2026-12-21. Starting revision `290da8511e23669f436dc34a1af371daba0558f0`.
The checkout had a pre-existing change to `source/91.pdf`. Preserve it.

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
| Connect contextual and morphology study to the core | Resolve context, target and source anchors to eligible snapshot units; persist contextual and transfer activity independently | Real pending catalog binding passed; activity persistence open |
| Evaluate contextual candidate selection | Compare exact lesson-context pairs over a fixed pool with abstention and independent provisional labels; track translation quality separately | Historical overlap measured; matched evaluation open |
| Expand and explain curriculum | Cover vocabulary, Cloze, Reading and morphology with source-linked reasons; compare fixed budgets and prevent year leakage | Existing exam practice and shadow evaluation; integrated expansion open |
| Validate scheduler and assessment | Replay existing history; distinguish review workload, unknown responses, delayed recall and transfer; compare deterministic scheduler baselines | Continuity and delayed review reporting passed; broader evaluation open |
| Consolidate pipeline | Discover and reuse valid inputs; build new versioned outputs; run real validation and learning smoke from one local entry point | Checkpoint CLI implemented; generation orchestration open |

## Next implementation step

Add a private review activity to the terminal pilot using the bound context
catalog. Keep pending material out of automatic scheduling. For material with
eligible review evidence, carry the activity type and exact content revision
into persistence, so contextual recall and transfer remain separately
observable. Test feedback order, interrupted attempts, restart and legacy
history replay against the actual pilot entry point. In parallel, prepare a
shared candidate sample from the two shortlists for semantic comparison.

Publication, legal review, production Android, and efficacy studies are outside
this mission.
