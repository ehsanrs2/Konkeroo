# M4 bounded daily quests and weekly progress

Tracking #114, parent #97. Baseline merged #113
(`f278663fceeb57b65c0763224fcdbe68fce31720`).

The owner accepted the Adventure visual gallery as an MVP; keep the selected
concept as the visual target. This phase prioritizes learning functionality,
not another art redesign. The existing learning, evidence and motivation
projections remain independent.

## Quest rules (provisional)

`english_exam.m4_quests` defines `quests-v1`, a read-only daily plan and
progress report. A caller explicitly starts a plan with one captured
eligible event history, the exact content and sense mapping scope, a
retained IANA day policy and UTC time. Choose 0–10 opportunities (default
5); zero opts out. These caps are product hypotheses, not validated dose
recommendations.

- **Review:** if any review is due at planning time, select up to the cap
  in scheduler due-time order, with at most one exact unit per sense cluster
  and distinct unit-type/prompt identity. Each opportunity records the
  previous committed event that established its due time.
- **Explore:** only if no review is due, optionally select eligible units
  from previously unattempted clusters and unseen unit-type/prompts,
  ranked by source count then exact unit identity. This is a simple
  motivation suggestion, not a replacement for the adaptive queue.
- **Rest:** no suitable opportunity exists. **Off:** user opts out.
  Neither state is a failure or a completed mission.

The denominator is the actual number selected, not an arbitrary quota;
a plan may contain fewer than the chosen cap. The frozen plan contains
a UTC start, local date, history sequence watermark and a canonical SHA-256
of the full captured event prefix. Its opportunity identities, scope, rule
and scheduler versions are rechecked on replay. The hash is an integrity
check against a trusted local store, not an authenticated grant.

Only the first subsequently committed event for an exact planned unit
can complete its opportunity. It must occur at or after planning time and
on the plan's local date. An early/backdated or different-date event consumes
that original opportunity without credit; later repeats cannot substitute
for it. Unplanned units and pre-plan events do not count. All self-ratings
count equally. Neither completion nor exploration implies correct recall,
retention or mastery. New opportunities becoming due later do not change
the frozen denominator. Always follow the actual adaptive queue first;
this engine must never change scheduling or override review priority.

Progress reports include the original plan, completion event references,
current evaluation time and whether the current local date differs from
the planned date. Prior valid completion remains visible after the date
changes, with no punishment or extra reward. The captured day policy stays
fixed for the life of a plan; preconfigured future zone changes apply.
If the caller needs to change the policy during travel, retire the plan
without penalty and start a new one with the retained append-only zone
history. A caller should retain one plan per local date; this MVP does
not enforce cross-plan uniqueness or persist plans. Do not use plan counts
as XP, leaderboard points or reward grants.

The weekly report reuses the existing Monday-based flexible day goal
(1–7 days or None). No new weekly scoring, mandatory daily streak,
or automatic reminders.

## API

For a configured existing learner store:

```python
from english_exam.m4_quests import evaluate_from_store, plan_from_store

daily = plan_from_store(
    store,
    learner_id,
    policy,
    now_utc,
    review_sha256=review_pin,
    audit_sha256=audit_pin,
    limit=5,
)
# Retain daily, then use the same plan after committed practice.
report = evaluate_from_store(store, daily, later_utc, weekly_target=5)
```

Pure functions accept a captured history and already validated eligible
metadata for synthetic testing. Store-facing APIs validate the pinned
mapping and scope. No database or content changes, no persistence, no
terminal or gallery integration yet. A plan includes private event
identifiers and must stay local. No real learner file is used here.

## Verification

Synthetic tests cover fixed denominator, due boundary, duplicate clusters
and prompts, exploration only without due work, rating neutrality,
late commits, local date expiry, IANA boundary, opt-out/rest, invalid limits,
gated history, duplicate event IDs, future history and altered plans/prefixes.
Run the repository's locked Python 3.12 source-independent CI, including
Ruff lint/format and whitespace checks, before merging. Local full clone
and Ruff are unavailable in this environment.

Next: optional local pilot integration with retained private plans and
Adventure quest display, then personal comparisons with comparable
denominators. XP/levels and multiplayer remain proposals requiring
independent scoring and safety design. Keep all scientific achievements
locked. #96 remains deferred, D-010 unchanged, and #97 open.
