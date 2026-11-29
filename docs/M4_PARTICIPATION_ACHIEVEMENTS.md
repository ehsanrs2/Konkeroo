# M4 participation achievement engine

Tracking #110, parent #97. Follows merged #109. Baseline main:
`6fa3ee9eb3440de8ec802510a56fc42e4fd1ac58`.

## Contract

`english_exam.m4_achievements` provides a read-only projection of the
existing committed learner history, not a new event store. It uses
`LearnerEventStore.adaptive_catalog` and the existing scheduler's validation
and interval function. It works with both legacy and evidence-bearing events,
without fabricating retrieval evidence. No database schema, interval, queue,
eligibility or content change. The pure projection accepts already validated
eligible metadata; the store-facing function is the normal entry point.

The initial rule version is `participation-v1`, tier `base`.
These thresholds are provisional product hypotheses, not validated
learning measures.

| Rule ID | Tag | Criterion |
| --- | --- | --- |
| first_step | START | First committed eligible rating, irrespective of rating |
| steady_learner | HABIT | Five distinct local dates in any inclusive seven-date window |
| review_ranger | REVIEW | 25 credited due-review opportunities |
| comeback | RETURN | Complete a due review at least seven elapsed days after the latest previous committed practice in this scope |
| word_explorer | VOCAB | Attempt 25 distinct eligible vocabulary sense clusters (committed ratings) |

A due opportunity requires the exact unit's previous scheduler due time
to be at or before the new event time. An early review does not earn credit
but still affects the original scheduler exactly as before. To limit farming,
credit at most one opportunity per cluster and local date, with at least
24 elapsed hours since the previous credited opportunity for that cluster.
Repeated revisions in the same cluster do not multiply credit. No bonus
for particular ratings, response speed or doing extra early reviews.
The scheduler's own interval policy still depends on ratings; these are
participation measures, not a fraud-proof scoring system.

Three rules (`memory_keeper`, `context_detective`, `exam_ready`) report
locked status, no target and no award. They cannot be unlocked by the
event count or self-assessment. Their prerequisites are validated delayed
recall with exposure tracking, independent fresh reading assessment and
held-out transfer assessment respectively.

## Identity, history and local day policy

An award identity is the tuple of learner, snapshot and review/audit mapping
scope, rule ID, rule version and tier. Evidence references are committed
event IDs; due-credit evidence includes the prior scheduling event as well
as completion. An award's earned timestamp is the maximum UTC timestamp
of its evidence. Reports also include an explicit evaluation timestamp and
day policy. The first qualifying committed prefix fixes the evidence for
an award; additional events do not regrant it. Commit order is preserved
even if a different unit is recorded with an earlier timestamp; such a
late record does not revoke a previously earned award. Comeback uses the
maximum prior committed timestamp, not a globally backdated event. The
existing scheduler still rejects invalid per-unit chronology.

No award rows are stored and no award/notification side effects occur.
This is deterministic replay, not an immutable persisted grant ledger or
an authorization boundary. A future client should diff stable identities
to display new awards; it must not celebrate every replay. Retain the
pinned source and rule versions to reproduce historical results. New
snapshots or cluster mappings are isolated; there is no cross-snapshot
award migration.

`DayPolicy` takes an immutable tuple of `ZoneChange(effective_at, zone)`
records. Begin at UTC epoch zero with an explicitly chosen IANA time zone.
Additional effective UTC times must strictly increase; use
`append_zone(..., last_evaluated_at=...)` for a future change. Retain the
previous entries rather than reinterpreting earlier dates after travel.
The report records the supplied policy, but this phase does not persist
or authenticate it; callers must retain it privately. Use the same
time-zone database revision for reproducible replay across environments;
future time-zone data changes or a rewritten policy can affect results.
Ambiguous DST wall-clock hours are resolved from the actual UTC timestamp.
No automatic OS-zone inference.

Weekly goals count distinct observed local dates from Monday through the
evaluation's local date (future local-date labels after westward travel
are excluded until reached). Choose 1–7 days, default 5, or None to opt out.
The current week resets without losing cumulative awards. No missed-day
penalties or streak reset. Steady Learner uses any seven-date window, not
the calendar week; its progress is the historical best window.

## Store-facing API

With an existing correctly configured local store (see the V2 pilot and
catalog expansion documents):

```python
from english_exam.m4_achievements import (
    DayPolicy,
    ZoneChange,
    evaluate_participation,
)

policy = DayPolicy((ZoneChange(0, "Asia/Tehran"),))  # example, choose explicitly
report = evaluate_participation(
    store,
    learner_id,
    policy,
    now_utc_epoch_seconds,
    review_sha256=review_pin,
    audit_sha256=audit_pin,
    weekly_target=5,  # or None
)
```

This phase implements the callable engine; it does not add a CLI screen,
profile gallery, icon assets, automatic notifications or a settings
persistence layer. The caller supplies and retains the time policy and
weekly goal. UI integration, original accessible SVGs, optional
celebrations, personal-best comparisons and cooperative/social features
are subsequent scoped tasks.

## Verification

- 76 targeted local pytest cases passed (35 new achievement cases,
  29 prior pilot, 3 prior practice, 9 prior catalog extension).
  Coverage includes empty history, thresholds, all ratings, due boundary,
  early review, duplicate-cluster cooldown, 7-day gap, replay stability,
  late commits, week reset, DST and travel, invalid zones and targets,
  isolated learners, gated events, invalid history and scheduler/evidence
  invariance. Both new Python Git blob hashes match the tested bytes.
  Local whitespace checks produced no errors.
- Private integration: rechecked outer/inner ZIP CRC and input pins;
  797 eligible units and 105 gated units remain unchanged. In a disposable
  V2 learner file using the 55-record catalog, generated 55 committed
  synthetic evidence-bearing events for 25 real eligible vocabulary
  clusters. The five participation awards were earned, three scientific
  rules stayed locked. Exact report replay after reopen, independent
  learner isolation and unchanged event/evidence histories, scheduler
  projection and learner file bytes during evaluation were verified.
  SQLite integrity and foreign-key checks passed; private input hashes
  were unchanged and the temporary learner file was removed.
- Local Python is 3.13.5; the locked Python 3.12 environment, Ruff and full
  clone are unavailable locally (network/cache restriction). Full locked
  tests, Ruff lint, format and whitespace checks must pass on GitHub Actions
  before merging.

These are software tests, not observed learner outcomes. No private source
text, learner events or databases are committed. D-010 remains unresolved;
#96 remains deferred. No Android or multiplayer implementation.
