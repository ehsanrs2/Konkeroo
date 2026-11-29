# M4 retained quests and Adventure integration

Tracking #116, parent #97. Follows merged #115.

## Private local plan retention

The opt-in V2 terminal pilot now starts or resumes a daily quest using
`m4_quest_plans.retained_daily_plan`. Supply an existing private directory
and explicit IANA zone history. Each exact learner/content/mapping scope
and local date has one file in that directory. The filename hashes the
scope; the file contains the full private plan, including learner and
event identifiers. Do not share, sync or commit these files. Back them up
privately alongside the matching learner history and retained day policy.

On POSIX the directory must deny group and other access (e.g. mode 0700)
and plan files are mode 0600. On other platforms configure private ACLs
yourself. Publication writes a complete temporary file, flushes it and
uses a hard link with exclusive destination creation; a pre-existing plan
is never overwritten. This requires a filesystem supporting hard links.
The directory is trusted, not an adversarial security boundary. This
does not guarantee power-loss durability or coordinated multi-client
operation. Use one pilot writer and close other clients.

Replay regenerates the canonical plan from the exact history prefix,
scope, current supplied zone policy and rule version, and compares
the complete serialized bytes. Corrupt, oversized, mismatched and
noncanonical files fail closed rather than silently resetting the quest.
A different requested limit does not replace today's plan, including an
off plan. Omitting the feature hides it without erasing any plan.
A new local date selects a different filename; older files remain.
A changed zone policy on the same local date will reject the existing
plan rather than reinterpret it. Omit the feature for the remainder
of that date if needed, and retain append-only zone history.
Changing directories, deleting files, or deliberately rewriting local
history is outside the one-plan-per-day contract; no authenticated award
ledger or cross-directory prevention is claimed.

## Terminal pilot

Use the existing pinned V2 command in M4_INTERACTIVE_PILOT_V2.md, adding:

```bash
--quest-dir /private/quests --zone 0=Asia/Tehran --quest-limit 5
```

Choose the appropriate zone and preserve repeated zone flags in order.
The quest limit is 0–10 (default 5), and applies only when creating a
missing plan. A zero limit creates an off plan. The optional CLI flags
are independent of existing session due/new limits; no change to the
adaptive queue, exercise assessment, commit or scheduling semantics.
Quest progress is printed before and after the session. A session crossing
midnight summarizes the original plan; it does not generate another plan.
Old invocations without quest flags retain the existing behavior.
A quest is advisory; it may include opportunities not served in a
particular bounded adaptive session. No additional reward is granted.

## Gallery

Use the existing pinned gallery command in M4_ADVENTURE_GALLERY.md,
adding `--quest-dir /private/quests` and the same zone history. The
exporter reads today's plan from its existing temporary learner backup
and never starts a missing plan. It evaluates weekly and quest progress
at the same timestamp. The panel appears only if a retained plan exists.
Both languages show date, kind, completion and a neutral rest/off state.
There are no raw identifiers, hashes or event references in the HTML.
The private plan files are not included in the exported page. Existing
offline, responsive, light/dark Adventure design remains unchanged.

## Verification and boundaries

Tests use synthetic data, including actual V2 store reopen, immutable
plan bytes, original limits, daily and learner separation, corrupt or
noncanonical plan rejection, changed policy, disabled plans, bilingual
aggregate rendering and CLI-to-gallery continuity. No owner learner
database is used. CI runs the locked Python 3.12 source-independent
suite and Ruff checks. No schema migration, source publication, new
scientific assessment, XP, level, multiplayer or Android implementation.
#96 remains deferred, D-010 unchanged, and #97 open.

Next: personal best comparisons over comparable opportunities, and
evaluate usability before designing additional rewards.
