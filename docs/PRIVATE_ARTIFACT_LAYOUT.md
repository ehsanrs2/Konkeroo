# Local private artifact layout

Tracking #181; owner-approved 2026-12-06. Local organization and
transport only, not database versioning (#96 remains deferred).

Use a private directory outside the checkout:

```text
konkeroo-private/
  corpus/
  lexical/
  morphology/
  contextual/
  rubrics/
  evaluation/
  v2-research/
  manifests/
  backups/
```

The registry in `private_artifact_layout.py` enumerates known filenames
and documented pins, including prior authored affix/context inputs,
rubric revisions and original handoff archives. The V1 shadow report
and M3 archive have observed digests only. Never substitute observed
hashes for documented pins. The tool looks at the organized destination,
the old flat private root and Downloads. It neither recursively
searches nor extracts archives. Missing files are explicit; conflicting
duplicates and pin mismatches are not copied. Existing flat paths
remain intact for historical scripts. Unknown files, source PDFs,
learner databases and the existing V2 research directory are excluded.
New research outputs and content revisions require separate explicit
manifest registration; this is not a comprehensive machine backup.

First run the read-only plan:

```bash
uv run --dev python -m english_exam.private_artifact_layout
```

Then apply with a fresh label:

```bash
chmod 700 "$HOME/konkeroo-private"
uv run --dev python -m english_exam.private_artifact_layout \
  --apply --label initial-layout --backup
```

New directories use mode 0700 and new files mode 0600 on POSIX.
Inspect permissions of pre-existing directories and files. Copies
are exclusive, verified by digest, never overwriting originals.
Manifest: manifests/layout-initial-layout.json. Optional backup:
backups/layout-initial-layout.zip, with manifest and only the
successfully copied/present registered artifacts; CRC and member
digests verified. A partial inventory is not a complete backup.
No encryption is provided; keep backups private and copy them to
a separate trusted local/offline storage device. The large V2 research
tree and live learner stores need a separately planned backup;
do not copy an open learner SQLite database as an ordinary file.

Missing artifacts do not fail the inventory; conflicts and pin
mismatches produce a nonzero exit. If interrupted, inspect partial
outputs and rerun with a fresh label; no automatic deletion.
Do not manually repin lost revisions. Recover exact bytes from
previous private transfers if available. If absent, author a new
explicitly identified provisional revision from pinned corpus evidence,
without claiming that the old bank is preserved. No new artifacts,
private data or local absolute paths are committed.

No changes to adaptive-v1, learner persistence, XP, scheduler,
eligibility, source pins, D-010 or publication.
