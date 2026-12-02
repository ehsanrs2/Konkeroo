# M4 disposable MVP usability workspace

Tracking #126, parent #97. Follows merged #125 (Adventure PNG UI).
This is a convenience harness for the existing private usability
protocol in [M4_XP_PREVIEW.md](M4_XP_PREVIEW.md), not a new learning
engine or evidence of usability or efficacy. No real exam sources,
learner files, accounts, telemetry, or owner feedback are used.

## Setup on Windows (PowerShell)

From a current repository checkout, with a working uv/Python 3.12:

```powershell
uv sync --locked --dev
$demo = Join-Path $HOME "Konkeroo-usability-demo"
uv run python -m english_exam.m4_demo init --workspace $demo
```

Choose a new directory outside the repository, with a private parent
and appropriate local permissions/ACLs. Do not reuse a real learner
directory. The path must not already exist. Initialization creates
five eligible original English/Persian meaning examples and one
intentionally gated synthetic unit, two provisional demonstration
rubrics, an empty V2 learner database, a quest directory, an initial
gallery and paired English fictional XP previews using the exact
owner-supplied Adventure art. All pins are derived from the generated
files. The ready marker is written last. If initialization fails,
inspect the incomplete workspace and choose a different new path;
the command does not erase or repair existing files.

No real learner content is needed. The generated inputs are illustrative
only, not validated exam material or a meaningful vocabulary syllabus.
The workspace is trusted local storage, not a tamper-proof sandbox.
Do not substitute real content, share session logs, or commit the workspace.
The default artwork root is the checkout; if necessary, use the same
verified `--assets-dir` option for init and gallery as for normal exports.

## Run the actual practice and gallery flows

```powershell
uv run python -m english_exam.m4_demo practice --workspace $demo
uv run python -m english_exam.m4_demo gallery --workspace $demo
```

Practice delegates to the existing V2 CLI with the pinned synthetic
inputs, a fixed synthetic learner ID, due limit 5, new limit 2, and
an optional retained quest of up to three opportunities. Demo dates
use UTC deliberately, not a guess about the owner's actual timezone.
The normal adaptive queue, evidence separation, ratings and commit
rules apply. No migration is requested. Repeat practice after quitting
to see the same daily plan; a changed limit applies only to a new date.
Gallery export reads a private temporary backup and makes a fresh
timestamped HTML file, printing its path. Open it in a browser.
Use `--without-quest` on practice to hide quests for that session
without deleting plans, or `--quest-limit 0` to start an off plan on
a date without a plan. Use `--no-weekly-goal` on gallery to hide its
weekly goal. Gallery includes personal review best when there is
sufficient matching closed-day history; it does not invent a baseline.

For the optional XP panel derived from the demo's recorded practice,
use the [opt-in progression pilot](M4_OPTIONAL_PROGRESSION.md).
Existing demo workspaces can be reused without initialization.
The [local display preferences](M4_DEMO_PREFERENCES.md) remember an
explicit XP choice per workspace, while export flags remain temporary.

## Owner tasks (record actual observations only)

Use the existing protocol, not the automated test answers as feedback.

| Task | Observe |
| --- | --- |
| First cue | Can you attempt unaided before choosing reveal or choices? |
| Feedback | Is unknown grading distinct from incorrect, and recognition distinct from recall? |
| Quit and resume | Is the retained plan and committed progress understandable? |
| Gallery | Can you identify earned, pending and scientific locked states, goal and quest? |
| Rest/opt-out | Can you turn off goals without believing you lost a badge? |
| Personal best | Is insufficient comparable history clearly neutral? |
| Responsive design | Is English readable at desktop and mobile widths? |

Open `with-xp.html` and `without-xp.html` in the workspace.
These use the same fictional three-badge scenario, separate from the
real demo history. Ask whether the level is useful, what it means,
whether it implies language mastery, and whether it encourages
unnecessary repetitions or late-night practice.

Record task success (unaided/assisted/not completed), confusion,
optional 1–5 clarity/usefulness/autonomy/pressure ratings and comments
privately. A simple owner response can state what was actually tried,
which version is preferred and why, whether any pressure or confusion
was observed, and any accessibility issue. Untried tasks remain
unassessed. Do not submit learner history, identifiers or raw answers.
No automated feedback is recorded or inferred.

## Verification and release gates

Synthetic tests exercise initialization, gated content exclusion,
nonoverwrite, actual V2 practice/restart, unknown versus assisted
evidence, read-only gallery export, opt-out, invalid workspace and
missing artwork. CI uses the normal locked Python 3.12 environment.
The owner reported successful functional checks and subsequently accepted
all five qualitative XP checks. See M4_PRIVATE_PROGRESSION.md for the
bounded private-gallery opt-in. Automated tests are not owner feedback,
learning efficacy evidence or independent accessibility certification.
No scheduler, eligibility, schema, asset bytes, real reward rules,
Android, cooperation or publication changes. #96 remains deferred,
D-010 unchanged, and #97 open.
