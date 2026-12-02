# Local demo display preferences

Tracking #130, parent #97. Follows merged #129, main
`91826e5a0dd17de848869cd24bc8372a6e442601`. The owner selected optional,
disableable XP and Level. This stage remembers only the display choice
in the disposable synthetic MVP workspace. It does not store a preference for the ordinary private learner gallery.
See [private progression](M4_PRIVATE_PROGRESSION.md) for per-export opt-in.

## Usage (existing workspace)

```bash
uv run python -m english_exam.m4_demo settings --workspace "$demo"
uv run python -m english_exam.m4_demo settings --workspace "$demo" --xp
uv run python -m english_exam.m4_demo gallery --workspace "$demo"
uv run python -m english_exam.m4_demo settings --workspace "$demo" --no-xp
uv run python -m english_exam.m4_demo gallery --workspace "$demo"
```

The status command reports On or Off. Missing settings mean Off, including
old workspaces. No reinitialization or migration is required. Explicit
settings changes apply to future demo gallery exports, across CLI restarts.
Old exports remain unchanged snapshots. The native disclosure heading in
an opt-in export only hides/shows that export; it does not save settings.

Use `gallery --xp` or `gallery --no-xp` for one export, without changing
the saved choice. These mutually exclusive flags are not accepted by
practice or init. Practice ignores the preference.

## Storage and failure contract

The only new state is `demo-preferences.json` in the selected existing
validated demo workspace. Format: canonical UTF-8/ASCII bytes, one line
and trailing LF, version `demo-preferences-v1` and boolean `show_xp`.
No preference file is needed to represent the default. No identifiers,
XP balances, timestamps, responses, or history are stored. No settings
are read from the operating system or transmitted.

A settings change validates the previous preference, writes a private
temporary file in the same directory, flushes it, then atomically replaces
the destination. Idempotent changes do not rewrite it. Directories,
symlinks, multiply linked files, wrong versions, extra fields, duplicate
keys, malformed or oversized contents are rejected rather than silently
overwritten. A failed replacement retains the previous file and cleans
up the temporary file when possible. This is trusted local single-writer
storage, not a hostile-filesystem, concurrency or power-loss guarantee.
Use a private parent directory and suitable OS ACLs.

An invalid preference prevents ordinary gallery export and settings
changes. Practice remains available. Explicit `gallery --no-xp` bypasses
the preference to preserve the ability to opt out. Inspect and manually
move the invalid preference aside before using saved settings again;
do not delete or alter learner data. Both explicit export overrides
bypass reading the preference and never rewrite it.

## Boundaries and verification

Tests cover default-off, explicit changes, canonical validation, links,
failed replacement, saved and one-export choices, practice independence,
and unchanged learner/content/catalog/quest bytes. No change to source
assets, participation awards, XP formula, scheduler, schema, scientific
locks, Android or publishing. Ordinary private gallery exports have a separate per-export opt-in
(see M4_PRIVATE_PROGRESSION.md). This sidecar remains demo-only.
Owner-reported acceptance does not establish learning efficacy or
independent accessibility certification.
#96 deferred; D-010 unchanged; #97 remains open.
