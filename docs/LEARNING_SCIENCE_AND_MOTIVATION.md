# Learning science, pedagogical design and motivation plan

Status: proposed research/design baseline, 2026-11-29. Tracking #95 and #97; merged pilot #94, main baseline 0589d97dacc9bd1a999d48ab03ea2ba07f2b120d. No database changes, runtime implementation, or efficacy claims in this PR. Owner explicitly defers database work (#96); D-010 remains open.

## Existing commitments and research audit

PRODUCT.md already commits to active recall, spaced practice, interleaving, contextual explanations, retention, confidence calibration, unseen-question transfer, quality-based streaks, daily quests and achievements without rewarding rapid guessing or meaningless activity. ARCHITECTURE.md already plans motivation and Android offline-first. M4_5_LEARNING_UNITS.md, M4_SPACED_REPETITION.md, M4_ADAPTIVE_QUEUE.md and M4_INTERACTIVE_PILOT.md document the private working baseline: self-rated covert recall, pilot-v1 per-unit intervals, adaptive-v1 queue, and terminal sessions. These are engineering checks, not learning trials. No comprehensive bibliography or executable achievement policy was found in the inspected handbook. Issue #95 records the earlier exercise-format and Persian grading research. Preserve these commitments, not stale milestone status summaries. This is a targeted narrative evidence review, not a systematic review with exhaustive searches or a new meta-analysis.

The owner's wording about modern neuroscience-based methods is interpreted as referring to contemporary learning science rather than a named Norin method; no specific method was identified. A named source can be added if clarified.

## Evidence register and implications

| Source | Evidence and limits | Proposed product implication |
| --- | --- | --- |
| [Weinstein et al. (2018), Teaching the science of learning](https://doi.org/10.1186/s41235-017-0087-y) | Tutorial review of six cognitive strategies: spacing, interleaving, retrieval, elaboration, concrete examples, dual coding. Not a test of this app. | Make these explicit curriculum/design tools, not decorative labels. |
| [Carpenter et al. (2022), science of effective learning](https://doi.org/10.1038/s44159-022-00089-1) | Review of spacing and retrieval. | Retain retrieval and spaced review; validate schedule separately. |
| [Agarwal et al. (2021), retrieval practice in classrooms](https://doi.org/10.1007/s10648-021-09595-9) | Applied systematic review supports retrieval. | Give genuine retrieval opportunities and corrective feedback. |
| [Smolen et al. (2016), mechanisms of spaced learning](https://doi.org/10.1038/nrn.2015.18) | Neuroscience review of spaced learning mechanisms. Cannot derive a universal human review interval. | Use spacing, not a biological claim about a fixed timer. |
| [Sleep and novel word learning (2021)](https://pubmed.ncbi.nlm.nih.gov/34549375/) | Systematic review/meta-analysis in healthy adults. | Do not incentivize midnight practice; allow rest and pause. |
| [Adult L2 neuroplasticity scoping review (2026)](https://pubmed.ncbi.nlm.nih.gov/42614766/) | Neuroimaging evidence of adaptations; heterogeneous studies and no direct validation of an app feature. | Use behavioral retention and transfer as endpoints, not brain activation proxies. |
| [Pan & Rickard (2018), transfer of test-enhanced learning](https://pubmed.ncbi.nlm.nih.gov/29733621/) | Meta-analysis; transfer varies with retrieval/target relation, elaboration and initial success. | Add fresh context and exam-style tasks, avoid equating translation recall with exam skill. |
| [van den Broek et al. (2023), stepwise MCQ](https://research-portal.uu.nl/en/publications/optimizing-multiple-choice-questions-for-retrieval-practice-delay/) | One classroom and three adult online experiments, three of four favored delayed options (4 s in experiments). | Prototype optional delayed options; do not make a four-second timer a universal prescription. |
| [Yu et al. (2025), covert vs overt retrieval](https://discovery.ucl.ac.uk/id/eprint/10209574/) | Meta-analysis, 18 studies/2,560 people; overt retrieval can have a small advantage. | Keep mental recall and optional typing; compare retention/time and distinguish evidence types. |
| [Rivers & Northern (2025), retrieval demand](https://doi.org/10.1007/s10648-025-10040-4) | Study of terms and definitions, not Persian grading. | Investigate response complexity as moderator of typing benefit. |
| [Authentic school classroom meta-analysis (2026)](https://doi.org/10.1007/s10648-026-10225-5) | Retrieval, distributed and interleaved practice; boundary conditions and sparse transfer evidence. School findings are not automatically adult exam preparation findings. | Evaluate in target population. |
| [Sailer & Homner (2020), gamification meta-analysis](https://doi.org/10.1007/s10648-019-09498-w) | Effects vary; competition combined with cooperation is promising. | Prefer constructive goals and cooperative challenges. |
| [Li, Hew & Du (2024), intrinsic motivation](https://doi.org/10.1007/s11423-023-10337-7) | 35 interventions/2,500 participants; small intrinsic motivation effect g=0.257, heterogeneity; autonomy and relatedness benefits, perceived competence limited. | Optional goals, informative feedback, attainable milestones, opt-out. |
| [Leaderboards in education (2024)](https://doi.org/10.1111/jcal.13077) | 20 articles/22 studies/29 interventions; results depend on leaderboard design. | No global XP leaderboard in MVP. |
| [Gamified foreign-language tools (2023)](https://pmc.ncbi.nlm.nih.gov/articles/PMC10135444/) | Systematic review, mixed measures and outcomes. | Measure delayed learning separately from enjoyment. |
| [Adult ESL competitive gamification (2026)](https://doi.org/10.1186/s40561-026-00447-z) | Review of 19 articles (2015–2024); head-to-head evidence for individual vs group competition limited. | Test individual goals first and voluntary teams later; do not assert superiority. |
| [Reward strategies review (2026)](https://doi.org/10.1016/j.edurev.2026.100766) | Context matters; informational low-stakes rewards may mitigate pressure. | No punitive streaks, prizes, purchases or controlling notifications. |

[Huberman Lab (2024)](https://www.hubermanlab.com/episode/optimal-protocols-for-studying-learning) is a secondary science communication source for finding hypotheses and studies, not independent proof of a protocol. Reject unsupported learning styles, fixed attention windows, dopamine hacks, and claims that neuroimaging alone proves efficacy. No clinical or brain-monitoring feature.

## Pedagogy v2 (proposal; #95)

Use a flexible learning loop: cue -> unaided attempt (mental or typed, or explicit abstention) -> optional stepwise choices -> corrective feedback -> self-assessment -> spaced review -> fresh context/transfer check. Preserve modes and hint exposure as separate evidence. Exam simulation uses authentic question format and separate timing; don't force typing into every exercise. Distinguish effort, recognition, matched typed recall, self-reported recall, unknown answer, and validated transfer. No automatic mastery from aided or self-reported success.

Persian orthographic comparison: Unicode NFC; explicit Arabic/Persian yeh/kaf mapping; controlled whitespace/ZWNJ variants, punctuation and reviewed sense-specific aliases. Do not remove all spaces, ignore negation, or accept fuzzy similarity as correctness. Unknown is not wrong. Keep raw text ephemeral by default, and adjudication distinct from alias approval. Existing event store remains unchanged until migration/evidence contract is reviewed. Add synthetic regression cases for half-space, orthographic variants, antonyms, ambiguous senses, contradictory responses, and hint-before/after boundaries.

Use relevant short examples, contrasts, explanations of why distractors fail and reading evidence location. Interleave genuinely distinct skills once basics understood; no random mixing assumption. Consider FSRS as a comparison baseline to pilot-v1; pin algorithms and avoid silently rewriting history. No efficacy claim for existing interval constants.

## Motivation architecture (proposal; #97)

Separate three projections: learning state (scheduler), evidence (what was attempted, aided, scored and when), and motivation (award rules/goals). Awards must never change intervals, gates, answer authority or evidence. Use local, optional progress, goals and badges first. No remote profiles or leaderboards now. Use existing committed history only for participation awards. Local date semantics require explicit IANA time zone with effective dates; do not reinterpret historical days after travel. Use capped distinct scheduled opportunities rather than click volume. No rewards tied to giving oneself Good/Easy, speed, endless retries or late-night activity. Return from rest is welcome, and cumulative badges are retained if a streak ends.

### Proposed catalog (thresholds are hypotheses)

| Stable ID / display tag | Rule sketch | Evidence requirement |
| --- | --- | --- |
| first_step / START | First eligible committed rating, regardless of rating | Existing event |
| steady_learner / HABIT | Practice on 5 distinct local days within a 7-day window; flexible rest | Event + day policy |
| review_ranger / REVIEW | 25 distinct eligible due-review opportunities completed | Replayed due-before-event state; no early/repeated farming |
| comeback / RETURN | First due-review completion after a gap of at least 7 days | Existing event + due projection |
| word_explorer / VOCAB | 25 distinct vocabulary concepts attempted | Validated mapping; participation only |
| memory_keeper / RETENTION | 25 distinct concepts with accepted unaided delayed recall at >=7 days since prior exposure | V2 verified assessment, exposure ledger; locked until implemented |
| context_detective / READING | 10 independently scored fresh reading tasks with evidence-based feedback | Reviewed fresh task and scoring; no duplicate prompt credit |
| exam_ready / TRANSFER | Meet a predeclared criterion on a held-out exam-style set | Held-out protocol; not a prediction of passing an exam |

Separate tag families for HABIT, REVIEW, VOCAB, GRAMMAR, READING, RETENTION, TRANSFER, TEAM. Display titles must describe the achievement, not label a person a master. Optional tier thresholds (e.g. 25/100/250) are to be tested, not final. Award once per learner/rule revision/tier, with immutable evidence refs and evaluated-at time. Deterministic replay of identical events must not regrant awards. Explain criteria, progress, evidence type and earned date; allow hiding celebrations. Future evidence rules require explicit versioned migration with no retroactive invented evidence. Exclude review-required units from all awards. No scoring by amount of private data contributed.

### Visual language

Original vector icon family, not copied from third-party assets: circular medal for participation, shield for sustained habits, compass for exploration, hourglass for due reviews, book/lens for reading, orbit/brain for retention, flag for transfer, linked rings for teamwork. Keep short text tags, title, explicit criteria and locked state. Use tier accent plus outline/shape and text, not color alone. Design for light/dark mode, RTL Persian and English, screen-reader descriptions, reduced motion and optional celebrations only after feedback. No rarity loot boxes or randomized prizes. Design mockups first, then SVG assets and contrast/accessibility review. Inspired by [GitHub achievements](https://docs.github.com/en/account-and-profile/reference/profile-reference) (specific actions, explain evidence) and [Duolingo social features](https://blog.duolingo.com/friends-social-features/) (milestones and shared quests); product descriptions are inspiration, not causal learning evidence.

### Constructive competition sequence

1. Personal best and flexible weekly target first; compare the learner with their own prior comparable baseline, not total time or XP. Display meaningful progress and explain denominators.
2. Optional cooperative pair/team goals using individually bounded due opportunities; no teammate penalty for taking breaks; only aggregate progress sharing with explicit consent.
3. Only after V2 scoring/validation and multiplayer privacy/abuse design, pilot opt-in weekly comparable cohorts with capped points for completed planned opportunities and independently scored fresh tasks. Define difficulty/exposure normalization, minimum sample size, tied ranks and a transparent rule; do not compare uncalibrated self-ratings. No public raw answers, identity, exact timestamps or low-rank shaming; leave league without consequence. No fake peers. If fairness cannot be established, retain personal goals instead.

## Evaluation and rollout

Phase P0 (this PR): evidence register, design assumptions and dependency map. Phase P1 (#95): review exercise/assessment contract and implement orthographic grading + evidence types using synthetic fixtures, then private pilot; delayed/assisted/unknown outcomes distinct. Phase P2 (#97): deterministic local participation awards and flexible goals, tests for duplicate/retry, gated units, time zones/day boundaries, rule revision, no mastery inflation or scheduler side effects. Phase P3: original visual badge gallery, accessibility, optional notifications and terminal/UX prototype; no Android implementation yet. Phase P4: reviewed learning-evidence achievements and a controlled evaluation of practice and motivation; compare FSRS independently. Phase P5: Android interface design and optional cooperative features; competitive cohorts only after fairness/privacy gates. Database versioning work #96 deferred; no database edits in this PR.

For the private single-user pilot, matched concept blocks assigned to covert, typed and stepwise/standard MCQ formats, with fresh delayed probes at 1/7/30 days (proposed). Balance baseline familiarity, time/exposure, content difficulty and order; avoid near-duplicate leakage across conditions, and avoid reusing one held-out item at every time point (testing itself changes memory). Measure delayed unaided recall and unseen context/reading transfer as primary learning outcomes, false acceptance/rejection and unknown rate for grading, time per retained item, voluntary adherence, perceived autonomy and pressure as secondary/guardrail metrics. Test motivation separately (e.g. badges on/off with same learning content, schedule and time budget; account for carryover and novelty). Predefine outcomes, exclusions, sample and comparisons before a larger randomized study; no general efficacy or causal inference from one learner. Retain features only with acceptable accuracy, learning/time tradeoffs and no material pressure or accessibility regression. Exact thresholds and study design require review.

## Boundaries

Keep all 105 review-required units and source/answer exceptions gated; no final verification, distribution, learner data transfer or D-010 change. Existing content and learner databases unchanged. This is a design document; no runtime code, tests, actual achievement assets or UI implemented. Open choices: scoring migration, alias review, tier cutoffs, day policy, FSRS dependency/licensing, evaluation sample/power, social privacy and fairness.
