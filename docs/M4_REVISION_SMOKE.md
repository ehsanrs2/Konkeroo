# Disposable rubric revision continuity smoke

Tracking #136, parent #95. Baseline merged #135; main
`939b12161acc3e21cf6dfe2358406528c340c0f2`.
V3 is an append-only expansion from 55 to 89 records. This stage
checks integration continuity, not semantic quality or a new rubric
revision. No learner input path is accepted.

## Local use

Use the same private content and catalog paths and pins from
[M4_RUBRIC_EXPANSION_V3.md](M4_RUBRIC_EXPANSION_V3.md), adding the
existing mapping pins:

```bash
uv run python -m english_exam.m4_revision_smoke \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --previous /private/konkeroo_m4_rubrics_private_v2.json \
  --previous-sha256 62ad5133b401a734e1a5b19f875a35bcc135b09fc136d2d056219fd551872b6c \
  --expanded /private/konkeroo_m4_rubrics_private_v3.json \
  --expanded-sha256 06ac9a59916bb797d9ed04f83db401c6a03ccb2c1c63e14a99f1b30232bb37cb \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158
```

Replace paths with actual private files. Expected output for V2 to V3:
34 additions, four events, three evidence rows, two completed V2 reviews.
The program never opens the owner's learner database. It creates a fresh
temporary V2 store, removes it on exit, and discards private practice
output. Use trusted local files and a private OS temporary directory.

## Checks

Validate both catalogs and require a nonempty append-only expansion.
Choose one old and one newly covered unit. Commit an unknown typed
attempt under the previous pin and a legacy rating on the ungraded unit.
Reopen under the new pin. Compare exact history, evidence, replayed
scheduler state, adaptive queue, participation report and cosmetic XP
before and after switching catalogs at the same fixed UTC time.
Run the actual V2 session with two due reviews, using the explicit
canonical aliases as synthetic scripted responses. Confirm historical
unknown and legacy rows remain unchanged; new typed matches use the
expanded pin. Reopen, verify replay equality, isolation, integrity,
foreign keys and input hashes. Only aggregate status is printed.
The scripted responses are not observed learner recall.

CI uses synthetic pinned content/catalogs with the actual V2 engine.
The full private corpus smoke is a separate local invocation; no
private catalog or learner data is included in CI. This checks two
representative units, not every rubric or browser UI. No claim of
independent semantic validation, improved recall or transfer, no
schema/scheduler/XP changes, no eligibility changes. #96 deferred,
D-010 unchanged, #95 and #97 open.
