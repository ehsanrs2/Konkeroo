# Scripted lexical shadow evaluation

Follow-up to #173. No runtime policy adoption. The evaluator runs four
scripted histories in separate temporary learner databases: fresh, mixed
ratings, one weak cluster with a still-unreviewed member if available,
and up to 24 overdue again events. These are synthetic engineering
scenarios, not actual learners, learning measurements or predictions.
Fixed timestamp, four due/new budgets (0/0, 2/5, 10/10, 20/20) and
three candidate windows (0, 10, 40) yield 48 comparisons. These are
exploratory choices, not optimized parameters. Small catalogs can limit
scenario coverage. Zero window is an identity control. Each comparison
shares the captured history between policies; the evaluator checks
baseline stability across windows, budget bounds and unchanged history.
The shared comparison checks due and progress equality. Report counts,
selected-set overlap and order changes, not unit IDs or learner events.
The current all-year lexical profile is not a held-out benchmark.

Run on a fresh private output path with existing pinned inputs:

```bash
uv run python -m english_exam.m4_shadow_evaluation \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --profile /private/konkeroo_unit_lexical_candidates_private_v1.json \
  --profile-sha256 f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7 \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --output /private/konkeroo_shadow_evaluation_v1.json
```

Use actual local paths; trusted private artifacts only. Exclusive output
creation, POSIX mode 0600; discard partial output after I/O errors.
No existing learner database is opened. No source or private content is
committed. Review actual coverage, overlap, context lesson readiness and
missing features before considering optional runtime adoption. No schema,
scheduler, XP, gate or release changes. No efficacy claim.
