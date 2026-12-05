# Current-corpus lexical priority shadow comparison

Tracking #172, parent #95. Follows merged #171. This is a read-only
comparison, not a change to the live adaptive-v1 policy.

The shared pure queue projection uses one captured eligible catalog and
learner event history for both policies. The baseline uses its existing
difficulty, source association count and stable identity ordering.
The candidate permutes only mapped slots in the first 40 unseen
candidates (configurable window 0–40), within equal difficulty, by
descending number of distinct observed years then surface count.
Ties retain baseline order. Unmapped slots and candidates beyond the
window retain their positions. This does not guarantee identical
selected unmapped units, because diversity and duplicate deferral can
interact with changed mapped order. Both policies use exactly the same
due-first, backlog, quotas, diversity and prompt-deduplication logic.
No learner events are created; due state and progress must match.

The pinned current-corpus unit lexical profile must cover exactly the
eligible catalog, match snapshot/review/audit pins and exact prompt,
cluster, kind, type and source count metadata. Null features retain
baseline fallback; invalid mappings or distributions fail closed.
Use trusted private inputs only. The profile includes all exam years;
this is NOT a held-out prediction experiment, sense-verified count or
validated measure of learning utility.

Call `english_exam.m4_priority_shadow.compare` with an existing
`LearnerEventStore`, learner ID and UTC integer epoch seconds, plus
keyword arguments `profile_path` (Path), `profile_sha256`,
`review_sha256`, `audit_sha256`, `due_limit`, `new_limit` and optional
`window`. Use a disposable copy of a learner database for initial
testing. The comparison itself does not write to the store. Return
both ordered new-item identity lists, overlap, mapped counts,
selected due count, event count and input pins. Keep results private.
Window zero is an identity control. No CLI or runtime adoption here.

Synthetic tests cover range ordering, zero window, unchanged baseline,
difficulty, due backlog, single history capture and mismatched profile.
Actual private comparison and full locked CI are pending at submission.
Next: run with the pinned 797-unit profile and disposable learner
states, compare multiple fixed budgets, inspect differences and missing
features, and report limits. No learning/retention conclusion from
selection differences. Context lesson readiness remains a separate
gate; no schema, XP, scheduler intervals, eligibility or release changes.
