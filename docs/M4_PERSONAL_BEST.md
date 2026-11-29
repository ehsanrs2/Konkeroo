# M4 personal review best

Tracking #118, parent #97. Follows merged #117.

## Scope and comparison contract

`personal-best-v1` is an optional read-only participation comparison,
not an ability estimate, an achievement grant, or an XP score. The
owner-approved Adventure MVP remains the visual standard.

Use the 28 closed local dates immediately before the current date.
Read only the retained plans for the exact learner, content snapshot
and review/audit mapping scope from the same private quest directory.
Validate each present file against the original canonical plan, pinned
metadata and captured committed history. Missing files, off, rest and
exploration plans are not comparison days; missing days are not zeros.
A review plan with zero completed opportunities is a valid observation.

Select the latest closed review day, then only earlier review plans
with the same requested limit and actual positive target. The minimum
baseline is three earlier matching days. If fewer exist, show the
sample size and no prior best. Otherwise report the largest completed
opportunity count among those earlier days; the latest day is a new
personal best only when its count strictly exceeds that baseline.
Equal results are not new records; lower results have no penalty.
The comparison is rolling, not a permanent record or award ledger.
Current-day incomplete or completed plans are excluded.

This is a coarse participation comparison. Equal denominators do not
establish equal difficulty, time available, start time, or retention.
No conclusions about learning efficacy, speed, accuracy or mastery
follow. The 28-day window and three-day minimum are provisional UX
choices, not statistically validated thresholds. No ranking of learners.

This first version supports only a single explicitly selected IANA zone
throughout the retained history. A policy containing additional zone
changes returns no comparison; do not rewrite history to enable it.
A historical file incompatible with the supplied single-zone policy or
current rule version fails closed rather than being silently discarded.
Historical files remain private. The 28-day reader makes no new plan,
does not alter any file or schedule, and validates even non-review
retained files before excluding them. It is not a tamper-proof ledger.

## Gallery usage

Add `--personal-best` to the existing gallery export command with
`--quest-dir` and the same zone and content/mapping pins. For example,
the additional flags are:

```bash
--quest-dir /private/quests --personal-best
```

The existing gallery command without the flag is unchanged. The optional
panel shows the latest review date and numerator/denominator, number of
earlier comparable dates, prior best when supported, and a neutral
rest message or new-best message. The English and Persian panels do not
expose raw answers, event IDs, learner IDs, hashes or other plan contents.
The actual comparison uses the gallery's temporary read-only-source
learner backup. No additional settings or database migration.

## Verification and next steps

Synthetic tests cover retained-history replay and non-mutation, day
closure, baseline minimum, different limit, ties, scope mismatch,
duplicate dates, missing days, zone changes, old records, corruption,
and bilingual aggregate rendering. Run locked Python 3.12 CI, lint and
format before merging. No actual learner database used.

Next: private MVP usability and participation measurement, followed
by evidence-informed XP/level design only if justified; do not turn
these counts into rewards automatically. Keep scientific achievements
locked, #97 open, #96 deferred and D-010 unchanged. No Android,
publication, multi-user scoring, or changes to the scheduler.
