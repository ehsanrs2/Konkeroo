# M4 Interactive Pilot v2

Issue: #105. Builds on merged #104 and the pedagogy v2 handoff (#106).
This is a private, provisional practice pilot, not a mastery or efficacy assessment.

## Usage

Keep the existing `english_exam.m4_pilot` entry point for the v1 learner database.
Use a fresh private learner database for the first V2 session. Extract the private
handoff bundle outside the repository and verify the SHA-256 pins in
[PEDAGOGY_V2_HANDOFF.md](PEDAGOGY_V2_HANDOFF.md).

From the repository root, with the locked development environment:

```bash
uv sync --locked --dev
uv run python -m english_exam.m4_pilot_v2 \
  --content ~/konkeroo-private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --catalog ~/konkeroo-private/konkeroo_m4_rubrics_private_v1.json \
  --catalog-sha256 01659e4eee7649671420d94a6eeaad2e3386357eae2003791ae1c351a58a0a75 \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --learner-db ~/konkeroo-private/learner-v2.sqlite3 \
  --learner-id local-pilot --due-limit 20 --new-limit 10
```

Adjust the paths to the actual private extraction directory. Reuse the same learner
ID and database across sessions. Both limits set to zero give a summary-only session.

## Interaction and evidence

The active V2 pilot uses English interface prompts, feedback labels and summaries.
Stored educational text, including Persian answers, explanations and grading
notes, is shown unchanged. The legacy V1 entry point remains unchanged.

- Start with an unassisted cue. For a catalog-backed unit, type an answer, use
  `:mental` after mental retrieval, or `:skip` to abstain. A leading literal
  colon is escaped with `::`. Ordinary text such as `q` is a typed response.
- Only after the initial attempt, choose `:reveal` or `:choices` if reviewed
  choices exist. Select 1–4 or abstain with `:skip`. No generated distractors.
- Feedback then shows the provisional expected answer, nonduplicate explanation,
  caveats, grading guidance and accepted aliases. Unknown typed answers are not
  automatically incorrect. Assisted recognition never replaces initial evidence.
- Independently self-rate initial recall: a/again, h/hard, g/good, e/easy.
  The existing scheduler and adaptive due/new queue are unchanged.
- Units without a catalog rubric explicitly use legacy self-assessment
  (`:mental` or `:skip` followed by rating); no synthetic evidence is recorded.
- `:quit`, EOF or Ctrl-C stop the session. An incomplete assessment is not
  committed. A failed evidence write is not downgraded into legacy self-rating.
- Session and cumulative summaries distinguish evidence from legacy events,
  typed matches, known incorrect and unknown responses, and assisted outcomes.
  Counts are participation and provisional evidence, not mastery.
  The next review time is displayed in the OS local timezone with UTC persistence.

The CLI does not persist raw typed responses. Terminal echo or scrollback may
contain private text; do not share session transcripts. Do not commit any private
content, catalogs, learner databases or personal records.

## Migration and recovery

Prefer a new V2 learner file. Existing v1 databases require explicit
`--allow-migration`; do not pass it routinely. Close all other learner clients,
make a separate private SQLite backup (using the SQLite backup API), verify
`PRAGMA integrity_check` and test opening a restored copy before migration.
Keep the original backup. The migration preflights content/catalog pins, review
mapping and learner ID using a temporary store; the existing atomic evidence
store validates and performs the migration. It does not create an automatic backup.
The old v1 client rejects v2 databases. To return to v1, restore a verified
pre-migration backup to a distinct file and use that file with the old client.
Events recorded after the backup will not be present there.

A bad catalog, incorrect pin or failed transaction must fail explicitly.
No automatic fallback to the old client. The pilot is intended for a single
local interactive writer; concurrent interactive sessions are not supported.

## Verification

- 29 new synthetic tests and 3 existing practice tests passed locally
  (Python 3.13.5). Tests cover attempt/choice/reveal sequencing, evidence
  separation, aborts, restart, due backlog, migration opt-in, failed writes,
  pinned inputs, legacy fallback and local time display.
- All eight reconstructed baseline modules matched their Git blob hashes.
  The four changed/new Python files match the locally tested bytes.
- Private CLI subprocess smoke: three completed events from the actual queue
  (two evidence-bearing and one legacy), including one matched response and
  one unknown response with correct assisted recognition. Reopen and summary,
  input hash equality, SQLite integrity and foreign-key checks passed.
  The disposable learner database was deleted. 797 eligible units, 105 gated
  units, 24 catalog rubrics. No private content or learner rows in the PR.
- Local environment could not clone the full repository or install the locked
  Python 3.12/Ruff environment (network and offline cache restrictions).
  Targeted pytest and whitespace checks passed; full-suite, Ruff lint and
  Ruff format must be verified by the repository CI before merge.

## Scope limits

No change to eligibility, scientific validation, content or scheduler policy.
The rubric catalog remains provisional and limited in coverage.
No achievement engine, Android implementation, exposure ledger or verified
mastery claims in this issue. D-010 and deferred issue #96 are unchanged.
