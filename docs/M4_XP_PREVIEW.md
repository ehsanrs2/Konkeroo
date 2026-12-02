# M4 Adventure XP/level candidate and private usability protocol

Tracking #120, parent #97. Baseline merged #119. The owner accepted
the Adventure gallery as MVP; the selected fantasy composition remains
the visual reference. The real gallery and interactive pilot do not
award or show XP in this phase.

## Evidence and decision

The existing [learning science review](LEARNING_SCIENCE_AND_MOTIVATION.md)
requires autonomy, limited participation incentives and a distinction
between engagement and learning. Two relevant reviews were rechecked:

- [Li, Hew and Du (2024)](https://doi.org/10.1007/s11423-023-10337-7):
  across 35 interventions and 2,500 participants, the pooled intrinsic
  motivation effect was small (Hedges' g = 0.257, 95% CI 0.043–0.471).
  The review also examines autonomy, relatedness and competence.
- [Sailer and Homner (2020)](https://doi.org/10.1007/s10648-019-09498-w):
  gamification outcomes depend on design and context; behavioral
  outcomes are not interchangeable with cognitive outcomes.

Neither review validates a particular XP exchange rate, level threshold,
or Konkeroo's rules. There is no observed usability or learning outcome
from this milestone. The safest baseline is the existing badge gallery
without XP. A finite cosmetic milestone alternative is now available
for a private usability comparison, not live use. Reject per-click,
per-minute, speed, self-rating, repeat-review and escalating streak
rewards. Do not automatically convert personal best or daily quest
counts into XP.

## Candidate milestone-preview-v1

Only five existing participation badge identities may be represented in
a fictional scenario. Each distinct identity contributes 100 hypothetical
XP once; 0–500 XP correspond to levels 1–6. Starting level is 1. Order
and repeated identities do not affect the result. Scientific badges and
unknown identities are rejected. There are no additional unlocks,
purchases, penalties, bonuses, rank comparisons or randomized rewards.
No intermediate progress is claimed between milestones.

| Hypothetical distinct badges | XP | Cosmetic title |
| --- | ---: | --- |
| 0 | 0 | Trailhead |
| 1 | 100 | Scout |
| 2 | 200 | Pathfinder |
| 3 | 300 | Voyager |
| 4 | 400 | Adventurer |
| 5 | 500 | Expedition complete |

This candidate intentionally finishes at five milestones. It may add no
useful information beyond the badges; prefer no XP if this proves true.
Do not invent additional levels to keep a learner playing. A future
version, if justified, requires separate review and explicit scope,
version and evidence rules. This preview is not a grant ledger and
does not accept a learner store, private files, raw responses or events.

## Run paired fictional previews

```bash
uv run python -m english_exam.m4_xp_preview --scenario 3 --language en --output /private/with-xp.html
uv run python -m english_exam.m4_xp_preview --scenario 3 --language en --without-xp --output /private/without-xp.html
```

Choose existing private parent directories and fresh filenames.
Scenarios 0–5 are fixed fictional badge sets, not real histories.
English is the default interface language, per the owner's decision.
Persian remains an explicit optional preview with `--language fa`.
Use the same scenario and language in both versions. Both are offline,
use verified owner-supplied Adventure PNGs (see [M4_ADVENTURE_PNG_UI.md](M4_ADVENTURE_PNG_UI.md)),
system fonts, explicit synthetic labels,
RTL/LTR and light/dark preference. The only intended variation is
the cosmetic XP/level panel. The demo does not represent every real
gallery feature and is not an accessibility or browser certification.
Existing V2 pilot, gallery, private quest files and scheduler unchanged.

## Owner usability check (not an efficacy study)

Use a disposable synthetic or separately backed-up private pilot.
Do not upload real learner history. The owner may keep notes locally.
For the existing MVP, using the documented pinned V2 and gallery
commands, check these tasks:

1. Start a session and explain the difference between unaided recall,
   optional choices, unknown grading and self-assessment.
2. Complete part of an optional daily quest, quit and reopen; identify
   remaining progress, and verify the original plan was retained.
3. Identify the weekly goal, how to opt out, and whether rest removes
   an earned badge (it must not).
4. Explain a participation badge versus a locked scientific badge.
   Interpret a personal-best numerator, denominator and sample size;
   insufficient history must not be interpreted as failure.
5. Export the gallery locally and inspect Persian/English reading order,
   mobile legibility, contrast and whether any unexpected private
   identifiers are visible.

Then open the paired fictional previews in counterbalanced order
(if more than one voluntary reviewer, alternate the order). Record
only task success (unaided/assisted/not completed), confusion,
optional ratings from 1–5 on clarity, usefulness, autonomy and pressure,
and optional comments. Ask what XP represents, whether it measures
language skill, what happens when resting, and what happens after
the final level. Ask which version is preferred and why. Do not treat
a preference or a single-user review as evidence of improved learning.
No app telemetry or survey collection is implemented. The owner reports successful functional testing and prefers optional,
disableable XP and Level (2026-12-01). On 2026-12-02 the owner confirmed all five qualitative acceptance checks,
including no perceived inappropriate practice pressure and suitable
readability. No numeric ratings or independent accessibility audit were supplied.

## Adoption gates

Before connecting any XP to real learner state: obtain explicit owner
feedback on the MVP and paired previews; correct privacy, comprehension
and accessibility blockers; require understandable opt-out, no perceived
pressure to repeat or study late, no mistaken mastery interpretation,
and an added informational benefit over badges alone. These are
qualitative product gates, not validated statistical thresholds.
If not met, keep the existing no-XP design. For later learning efficacy
evaluation, use delayed unaided recall and fresh transfer outcomes
with matched content and exposure, separately from motivation as
described in the evidence baseline. Do not claim efficacy from tests.

## Verification and boundaries

Synthetic tests cover finite levels, order/repeat invariance,
scientific badge exclusion, paired localized offline HTML, invalid
scenarios and exclusive output. CI checks the full locked Python 3.12
suite and lint/format. The preview has no store or scheduler integration,
no real award, database change or multiplayer feature. #96 remains
deferred, D-010 unchanged, and #97 open.

The owner subsequently accepted the optional display after the demo pilot.
See [private learner progression](M4_PRIVATE_PROGRESSION.md) for the
bounded explicit opt-in export. Wider release and learning efficacy
remain gated.
Cooperation remains downstream of consent and fairness design; Android
and publication remain downstream of their existing gates.
