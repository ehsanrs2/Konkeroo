# Konkeroo — executable project roadmap

**Baseline:** 2026-12-29, main `4cb7ab9caa1ca276896e01a8fbc1c6a8933663c0` (PR #222 merged
2026-12-28). Main CI: [1026 passed, 38 source-dependent skips](https://github.com/ehsanrs2/Konkeroo/actions/runs/52263331871);
Codex reports 1064 local tests and private pipeline r14. These are software
and reported private integration results, not independent educational validation.

This is the canonical forward plan and execution order, not a delivery date
or a claim that the full product is complete. [Core mission](CORE_COMPLETION_MISSION.md)
holds detailed acceptance evidence, commands, private pins and historical
checkpoints. [Previous roadmap at the baseline revision](https://github.com/ehsanrs2/Konkeroo/blob/4cb7ab9caa1ca276896e01a8fbc1c6a8933663c0/docs/ROADMAP.md)
preserves all M0–M9, M4 sub-milestones, source-family history, and links.
Historical identifiers remain valid for traceability, not current prerequisites.

## 1. Product outcome and binding constraints

Build an offline-friendly adaptive English learning system for Iranian Computer
Engineering master's exams. Prioritize learning correct English, not memorizing
answer positions. The two current engineering objectives are an integrated,
reproducible educational knowledge core and an intelligent learning core with
a stable application-facing interface. Android is the downstream product
milestone; production Android implementation is outside the current core mission.
The roadmap covers the full product, including deferred work, without
authorizing a public release or changing existing approval boundaries.

- English is the default interface; preserve Persian translations, meanings,
  explanations and accepted answers. New vocabulary study must use a meaningful
  reviewed sentence, exact target sense/POS, and explicit valid morphology where
  appropriate. Bare recall is supplemental assessment, not a complete new lesson.
- Use active recall, spaced repetition, contextual variation, feedback,
  interleaving and transfer. Separate exposure, recognition, typed/covert recall,
  aided responses, self-assessment, objective correctness, uncertainty, delayed
  retention and transfer; no automatic mastery propagation across senses or families.
- Preserve original sources, separate source/AI/final answer authority, preserve
  printed defects and revision-bound educational overlays. Keep all gated content
  excluded from ordinary scheduling and mastery unless the existing eligibility
  contract is actually satisfied.
- Private development only. Legal/copyright/licensing investigations, public
  redistribution/release, commercialization and human-subject efficacy studies
  are deferred. D-010 and existing attribution, privacy and release protections
  remain unchanged. No external AI API or private-data upload without authorization.
- Preserve the deferred #96 general database redesign decision. Scoped compatible
  migrations needed for the core are allowed with explicit migration, backups,
  rollback and replay tests; never experiment on the owner's learner database.

See [PRODUCT](PRODUCT.md), [DECISIONS](DECISIONS.md), [DATA_GOVERNANCE](DATA_GOVERNANCE.md),
[learning science](LEARNING_SCIENCE_AND_MOTIVATION.md) and
[context/morphology](M4_CONTEXT_MORPHOLOGY.md). These constraints take precedence
over examples in the roadmap.

## 2. Verified engineering baseline and remaining content gates

| Area | Current baseline | Not established |
| --- | --- | --- |
| Corpus acquisition and reconciliation | 1391–1405; 430 questions, 1720 options, 62 passages, owner-confirmed content; 409 AI selections, 21 abstentions; 260 aligned key candidates (251 agreements, 2 disagreements, 7 aligned abstentions), 170 alignment-blocked | Final verified answers; official 1405 key; full key alignment |
| Educational knowledge | 902 provisional units, 862 provisional clusters, 797 existing private-practice-eligible units, 105 gated; 571 eligible units with 572 source-question links; 247 agreement questions eligible for private recognition (83 Vocabulary, 39 Cloze, 125 Reading) | All questions eligible; independent semantic correctness |
| Lexical evidence | 24724 token occurrences, 4708 surfaces, OEWN 2025, Nonkid 5000, 504 overlap, 3984 phrase candidates; 195 provisional affix identities, 62 drafts / 57 headwords, 25 transfer exercises in separate affix ledger | Verified sense inventory; all lexical forms are learning targets |
| Context evidence | 535 preserved candidate rows, 162 shortlist references across 43/62 drafts; 160 locked assistant-provisional blind judgments; 40 bound pending R1 contextual lessons, 25 morphology analyses, 14 probes, three provisional phrase patterns in curriculum V5 | Independent judgments, reviewed candidate translations, real owner decisions activating pending contexts |
| Runtime | V2 CLI, schema 3 shared storage, migration/rollback/replay, due-first adaptive queue, time-budget prefix, activity diversity, separate exam/phrase/family/context outcomes and partial exposure tracking | Validated mastery for new modes, calibrated time costs, complete exposure history, stable application interface |
| Motivation | Adventure assets, local participation awards, weekly goals, quests, personal best, optional XP/Level default off | Integrated product experience, retention-based awards without valid evidence, efficacy |
| Integration | Pinned private curriculum V5, repeatable validation/evaluation pipeline and disposable real restart workflows | Upstream reconstruction of missing artifacts, comprehensive client contract, real authorized context scheduling |

The affix ledger's 62 drafts/25 exercises and the runtime R1 bank's 40 lessons/14
probes are distinct sets. Never add their counts or imply review eligibility.
The historical R2 bank has 60 provisional lessons; verify its availability and
pins before claiming coverage. Use exact identities and revision-bound joins.

## 3. Active milestones and acceptance gates

Statuses: COMPLETE means implemented and validated in the stated scope;
PARTIAL means substantive work remains; NOT_STARTED means no accepted
implementation evidence; BLOCKED requires an external input/decision;
DEFERRED_OUT_OF_SCOPE is not an active obligation. A blocked gate is not
permission to bypass it. The core mission acceptance matrix remains the detailed
source of truth and must be updated alongside this summary.

| ID | Workstream | Baseline | Dependencies | Exit gate |
| --- | --- | --- | --- | --- |
| R0 | Engineering, provenance and reproducibility safeguards | COMPLETE (current baseline) | None | Maintain clean required CI, private data isolation, immutable sources, explicit versions and migration safety |
| R1 | Artifact dependency and incremental generation | PARTIAL | R0 | Registry of immutable/authored/derived inputs; detect missing/stale/cycles; rebuild supported contextual artifacts from authoritative pins; deterministic compare, safe reuse and interruption recovery; real pipeline in disposable outputs |
| R2 | Exam source knowledge and reconciliation | PARTIAL | R0, R1 where needed | All 430 questions accounted for with provenance; resolve supported blocked alignments or explicitly exclude, preserve 1405/no official key and conflicts; source-linked skill/exam activities without fabricated answer authority |
| R3 | Lexical identity and curriculum evidence | PARTIAL | R1, R2 | Distinct lemma/POS/sense/form/derivation/phrase/theme identities; source-linked priority with role/year/range, usefulness, technical vocabulary and prerequisites; coverage/exclusion audit and fixed-budget comparison without holdout leakage |
| R4 | Context-first content and assessment resources | PARTIAL | R1, R3 | Versioned study/retrieval examples, Persian translations, naturalness and sense/POS checks, alternatives, rubrics and feedback; compact review package; pending contexts remain isolated |
| R4a | Independent semantic/translation validation | BLOCKED | R4, fresh independent labels | Lock new sample before comparison; measure agreement and uncertainty; separate provisional and independent judgments |
| R4b | Owner activation decisions | BLOCKED | R4, actual owner decisions | Exact reviewed resource/rubric pins, explicit allow_private decisions and opt-in; reject stale/conflicting decisions; no fabricated approval |
| R5 | Unified activity and assessment integration | PARTIAL | R2–R4 | Contextual recall, semantic contrasts, Cloze, Reading, exam recognition, word formation, semantic morphology, collocation and inference use coherent activity/feedback/evidence contracts; distinguish unknown, partial, assisted and objective outcomes; use eligible content or explicitly isolated previews |
| R6 | Learner state, scheduling and analytics | PARTIAL | R5 (incremental), R0 | Preserve completed storage/replay; sense/activity-specific longitudinal projections, confidence calibration where observed, delayed recall and exposure coverage; due-first, prerequisite-aware time budgets, deferral explanations and diverse response simulations; no invented unseen or mastery claims |
| R7 | Stable application-facing interface | PARTIAL | R5, R6 (iterate early) | Versioned serializable session/content/assessment/feedback/progress contracts independent of terminal I/O; transitions, answer reveal, idempotent submission, stale revisions, interruption and restart tested; no unnecessary server |
| R8 | Integrated private core acceptance | PARTIAL | R1–R7, R4a/b for claims or activities that require them | Run reproducible catalog and client-facing learning cycle using real available eligible content and disposable learner histories; demonstrate evidence changes next eligible session; negative/partial/unknown/duplicate/interrupted cases; report residual blocked content separately |
| R9 | Local motivation and usability integration | PARTIAL | R6–R8 as applicable | Reuse Adventure assets, goals/quests/badges and optional default-off XP; accessible English/Persian presentation; no scheduler/mastery side effects; keep retention/transfer awards locked without valid evidence; private usability harness |
| R10 | Offline Android MVP | DEFERRED_OUT_OF_SCOPE (current core mission) | R7, R8; applicable reviewed content and product scope gate | When separately in scope, choose justified stack (Kotlin/Compose/Room is proposed); implement private/offline client, accessibility, local persistence/migrations and content versioning; do not duplicate core rules; no public dataset bundling |
| R11 | Educational outcome evaluation | PARTIAL for technical evaluation infrastructure; human study deferred | R3–R9 | Preregister appropriate fresh delayed recall/transfer and workload evaluation protocol, avoid test leakage, distinguish synthetic behavior from actual learning; independent human efficacy study requires separate scope |
| R12 | Public release, rights and commercialization | DEFERRED_OUT_OF_SCOPE | Explicit future authorization, existing release gates | No work on legal analysis or publication now; preserve D-010 and source/privacy safeguards |

R4a and R4b block only the claims/activation that require them, not independent
engineering, provisional authoring, synthetic contract tests or eligible legacy
practice. Do not treat R8 technical readiness as complete semantic approval.
R9 may proceed in parallel where it can use the existing private demo. R10
preparation through R7 is in scope; production Android and publication are not.
No fixed number of phases, PRs or lessons is required; select meaningful
bounded curriculum increments rather than trying to curate every surface form
before proving a working vertical slice.

## 4. Execution priority and autonomous loop

Immediate next step: R1, as recorded at the end of Phase V in the core mission:
implement a dependency registry and versioned contextual bank reconstruction
from pinned inputs with byte comparison. If the authoritative authored inputs
are missing, report the precise gap; do not invent historical bytes. Reuse
existing builders/validators and distinguish reproducible derived artifacts
from original human/assistant-authored decisions.

After that, pick the highest-impact ready acceptance criterion, not a fixed
phase number. Advance R3/R4 content readiness, R5/R6 activity and learner
integration, and R7 client contracts in parallel where safe. Keep R8 a
continuously exercised vertical slice, rather than postponing integration until
all content is complete. Resolve R2 source exceptions in bounded batches; do
not restart generic OCR work merely to expand infrastructure. Advance R9 where
it does not depend on unresolved decisions. Use the evaluation results to
choose practical improvements, not to tune against the locked 160-row sample
and relabel it independent.

For each iteration:

1. Read applicable AGENTS, current main/working-tree state, this roadmap,
   core mission matrix and relevant decision/implementation evidence.
2. Select ready work by dependencies, risk, educational value and missing
   acceptance evidence. Plan internally and implement; do not wait for
   routine owner approval or a new prompt after each checkpoint.
3. Run focused tests, real private checks where available, and appropriate
   regression/integration evaluation. Inspect changes and preserve historical
   inputs, owner modifications and learner state.
4. Commit coherent increments and open/update focused PRs. Review the exact
   diff, verify required CI and follow repository merge/review rules. If merge
   requires an external review, continue non-conflicting work rather than
   bypassing it or stopping all development.
5. Update this roadmap's status summary, the detailed mission matrix, decision
   records for changed contracts, and the exact next action. Immediately
   select the next ready criterion and continue within the available execution
   budget; successful tests, one commit, one PR or a phase boundary are not
   reasons to stop.
6. Consolidate genuinely blocked items and needed owner inputs, then continue
   unrelated work. Stop only when no in-scope actionable work remains, a
   genuine execution limitation is reached, or the next action is unsafe
   without an external decision. Save a tested continuation checkpoint.

Engineering choices (ordering, architecture, algorithms, dependencies,
refactoring, schema design, benchmarks and PR granularity) are delegated to
Codex within the recorded constraints. Do not require per-item owner
confirmation for provisional development (D-013/D-014). Do require actual
owner/independent evidence for gates that specifically depend on it. Do not
silently change product scope, evidence authority or release policy.

## 5. Local environment and reproducibility

- Repository: `$HOME/project/My/English`; private root:
  `$HOME/konkeroo-private`; discover `artifacts/`, `contextual/`,
  `rubrics/`, `tatoeba/`, `evaluation/` and other actual local paths.
- Current private entry point: `uv run --locked --no-sync python -m english_exam.m4_core_pipeline`
  after `uv sync --locked --dev`. Consult the mission document for exact V5
  demo and digest pins; discover newer valid revisions instead of assuming
  filenames. Owner review package: `evaluation/core-pipeline/context-owner-review-v1.json`
  under the private root. No decisions are prefilled.
- Preserve unrelated modifications, including the reported `source/91.pdf`.
  Do not use destructive Git commands or write to source media. Use separate
  worktrees if needed. Source archives and owner inputs remain immutable.
  Use versioned private outputs, restrictive permissions, and disposable
  learner databases/copies. Never stage private data, source media or secrets.
- Validate missing inputs instead of inventing them. Separate synthetic,
  source-present, private real-data and independent educational evidence.

## 6. Definition of done and progress reporting

For every milestone record exact code/tests, input revisions, real execution
results or explicit skips, remaining uncertainties, and next dependencies.
Use the stated exit gates and the detailed acceptance matrix rather than
subjective percentages. At each substantial checkpoint run applicable:

```sh
uv sync --locked --dev
uv lock --check
uv run pytest
uv run ruff check .
uv run ruff format --check .
git diff --check
```

Run the real private pipeline and appropriate end-to-end/recovery checks.
Inspect staged diffs for private data and preserve required CI/review gates.
A green CI is not proof of semantic approval, real-data readiness, learning
efficacy or publication permission. Keep technical completion, actual content
eligibility and independent validation separately reported.

A core acceptance report must name the runnable entry points, supported
activities, versioned client contracts, actual test results, verified Git
revision, remaining blockers, and conditions for product development. If the
agent must stop, record the highest-priority ready next task so a subsequent
session can resume from the roadmap without a new phase-specific prompt.
