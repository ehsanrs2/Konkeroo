# Synthetic context and morphology demo

Tracking #158, parent #95. Follows merged #157, main
`b8a6c272702c64cd783af74aacf1c5facee84bee`. Integrates the locally delivered
2026-12-04 prototype into the repository. The previous ZIP and rendered
HTML are not committed. The five original lessons and their study,
recall and inference sentences are retained. The renderer now uses
AdventureArt.brand() and the existing approved star mascot rather than
a separate asset loader and explorer mascot. The gallery allowlist and
asset bytes remain unchanged.

## Scope and operation

```bash
uv run python -m english_exam.m4_context_demo \
  --output /tmp/konkeroo-context-demo.html
uv run --dev python -m pytest -q tests/test_m4_context_demo.py
```

Open the new HTML file in a JavaScript-enabled browser. The default
artwork directory is the pinned checkout library; use --assets-dir
for another verified copy. The output uses exclusive creation, mode
0600 on POSIX. Choose a fresh path. No network requests are needed.
The CSP authorizes the embedded script by its SHA-256 hash and permits
only embedded images and inline styles. No new runtime dependencies.

Five original synthetic lessons (not exam excerpts): unpredictable,
reusable, misinterpret, robust and understand. Study begins with a
sentence, followed by explicit reveal of the Persian meaning,
translation and valid word parts. Recall uses a different sentence
with feedback hidden until requested. Three transparent examples
include a separate word-part recall and novel-form inference task.
The others teach the whole word without forced segmentation.
English controls and Persian learning support remain distinct.
A transfer form is unstudied in this demo, not necessarily unknown
to the learner. Context can provide clues; no unaided recall claim.

Structural validation checks exact target span, sentence length and
punctuation, distinct study/recall, explicit component order,
written-form reconstruction, no forced segmentation, unique target
and transfer forms, and nonempty feedback. It is not a semantic
validator or general morphology parser. The material is authored and
provisionally reviewed; naturalness, meaning, POS, answer clues and
transfer difficulty need independent review.

Optional text is transient and cleared on stage/lesson navigation.
No grading, storage, XP, scheduler, real learner state, content
database, gates or original source changes. The learner may reveal
after a mental attempt or skip; neither is recorded as evidence.
All answers are in the local HTML, so it is not a secure assessment.
No accessibility certification or efficacy claim.

## Validation boundary

The prior local prototype passed 16 tests under Python 3.13 and a
Chromium smoke of the five lessons at 1440x900 and 390x844, with HTML
loaded via set_content because direct local navigation was blocked
in the browser sandbox. Those results apply to the earlier artifact,
not automatically to this revised renderer. Repository regression
tests cover the actual integrated renderer, exact pinned embedded
art, CSP script hash, validation, determinism and no overwrite.
Full locked CI is required. Integrated browser and owner usability
review remain separate; no Playwright dependency is added.

Next: validate the integrated demo with the owner, then build pinned
private context lesson and affix curriculum reviews. Preserve all
105 gates, existing history and due-first scheduling. Priority
shadow comparison and private V2-to-V3 continuity smoke are separate
pending tasks. #96 deferred, D-010 unchanged, #95 and #97 open.

## Owner functional smoke

On 2026-12-05 the owner reported successful local execution after
merging #159. This is functional smoke, not detailed usability feedback,
independently observed browser behavior or learning efficacy.
