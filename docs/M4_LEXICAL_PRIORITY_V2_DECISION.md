# Lexical priority evaluation V2 — research decision

Tracking #175; parent #95. Follows the scripted shadow evaluator
(#173 follow-up). Owner-supplied local Codex research completion report,
robustness analysis and recommendation reviewed on 2026-12-06.
This checkpoint records reported aggregate evidence and a development
decision, not an independently rerun research package. The raw matrices,
full experiment manifests and completion audit remain private and were
not independently inspected for this checkpoint.

## Decision

Retain adaptive-v1 as the operative private pilot policy. Keep lexical
priority variants shadow-only. Corpus support remains useful for content
authoring and descriptive analysis, but there is no justified replacement
policy or universal role weighting. No runtime, grading, scheduling,
XP, eligibility, schema, source pin or publication changes.

## Reported research scope and findings

- V1: byte-identical reproduction, all 48 comparisons audited.
- V2: 2,458,080 open-loop policy-result rows, 12 policies, six windows,
  five new-item budgets, 2,700 synthetic histories, 15 scenario families
  and 30 seeds. All 15 final scenario condition checks passed.
- Closed-loop: 2,160 runs, 6,480 snapshots at 10, 30 and 60 sessions.
- Weight sensitivity: 11,520 paired cases; 21 configurations on the
  declared descriptive Pareto front, not an educational optimum.
- At window 40 / new budget 10, range/dispersion rules increased
  observed year range by about 0.37 years (seed-cluster interval
  0.35–0.40); surface-frequency and role-aware rules increased mean
  frequency by about 0.65 (0.58–0.71). These are in-objective measures.
  Changed selections reduced overlap with adaptive-v1.
- At that window/budget, median-seed Jaccard was 0.571 balanced,
  0.578 option-heavy, 0.570 stem-heavy and 0.468 passage-heavy.
  No policy dominates stability, coverage, diversity, missing-feature
  access and rare exposure.
- Due identity/order, quotas, eligibility, determinism, zero-window
  identity and history preservation passed reported research checks.

Paired bootstrap intervals use 30 seed clusters, averaging repeated
conditions within seed before 2,000 resamples. They describe the
synthetic design, not population-level effects. Rows are not independent
learners. Closed-loop results depend on the fixed synthetic GOOD rating
assumption. The all-year feature map and current concept mapping are
future-informed; no unseen-exam prediction or learning efficacy claim.

## Remaining issues and follow-up

513 of 797 eligible revisions have surface features; 284 lack them,
including units outside vocabulary scope. Missing features are not zero
priority. In the high-budget missing-feature condition the reported
median unmapped selection was one; tight quotas usually selected none.
Repeated deferral remains unresolved. Separate out-of-scope units from
ambiguous/unlinked, unobserved and non-surface labels before proposing
coverage remedies. Do not equate missing features with rare words.

Research candidates only: combo_year_dispersion and combo_role_range
(window 30, new budget 10), range_first (window 40, new budget 5).
Not authorized for runtime adoption. Any future proposal requires
review of historical feature reconstruction, missing-feature access,
realistic due-load behavior, a separate shadow period, explicit owner
review and rollback plan.

Resume context-first curriculum work: recover or regenerate pinned
private inventories, author and review sentence pairs and separate
affix/inference exercises, then expand lesson coverage. Prepare a
separate preregistered learner evaluation with delayed recall and
novel-word transfer, matched exposure/time and baseline measurement.
No synthetic rating trajectory establishes retention or transfer.

## Validation and provenance

Owner-reported: 862 repository tests and five isolated research tests
passed; sync, lock, lint and diff checks passed. Ruff formatting reported
one unchanged discrepancy in docs/M4_QUESTS.md; not a full green format
claim. Private input and improved source/91.pdf hashes were reported
unchanged. The improved PDF is an owner-local replacement, not a
validated new source revision; no source files or pins changed here.

Reported corrected attempts: partial sequential projection, a
coverage-key type mismatch during metric enrichment, three repaired
multi-weak-cluster histories and a supplemental sparse-due cohort.
Original failed artifacts were retained privately. Final checks do not
erase the failed attempts.

Private reports retained locally: V1_REPRODUCTION_AUDIT.md,
V2_RESEARCH_REPORT.md, robustness_analysis.md, recommendation.md,
completion_audit.json and input/output hash manifests. Do not commit
private matrices, unit identities, raw exam text or learner events.
No D-010 release change; 105 gated units remain excluded; #96 deferred.
