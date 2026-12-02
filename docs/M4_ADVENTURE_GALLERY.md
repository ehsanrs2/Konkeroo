# Konkeroo Adventure: visual identity and local achievement gallery

Tracking #112, parent #97; baseline merged #111 (`393e43875bbc932feff2613b704dfc9726c6436f`).

## Owner-selected design reference

The owner selected the game-inspired navy/purple fantasy achievement dashboard in chat,
then approved proceeding with the Persian adaptation. Both are design references, not
screenshots of the running product. Retain the exact source artwork privately with
the following reference fingerprints:

- Owner-selected English composition, `807f4222-42aa-445a-97f7-d3096814dcd1.webp`:
  SHA-256 `dbe45b3daa07a411840b01d11fcd9d8a2428315d573f1e416b70cc695ed448f0`.
- Persian concept, `konkeroo_achievements_in_a_magical_world.png`:
  SHA-256 `f56243d14ad4f2e65d992bfc7f21a6f955fdd05bee21de8bfab75fb1c27c266d`.

The art direction is **Konkeroo Adventure**: a cheerful kangaroo explorer,
fantasy landscape, deep navy and purple, warm gold highlights, rounded panels,
jewel-enamel medallions with beveled metal rims, laurels, a distinctive central
motif and a consistent silhouette. Inspired by the visual richness of RPG/Dota
and GitHub achievement art, not copied brand assets. The HTML/SVG prototype
uses original scalable vector interpretations of the reference; it does not
yet reproduce the high-detail painted scenery or 3D mascot. The reference
raster files are not tracked in this PR. Keep them as a target for later
art refinement, rather than silently reverting to flat icons.

The owner subsequently accepted this visual implementation as the MVP; retain the
selected reference for later production art refinement. See #114.

## Implemented

The SVG implementation below describes the original MVP. The current gallery
uses the owner-supplied PNG library; see [M4_ADVENTURE_PNG_UI.md](M4_ADVENTURE_PNG_UI.md).
The participation and privacy contracts still apply.

`m4_badge_art.py` provides eight original decorative SVGs and the explorer
mascot (`konkeroo-adventure-v1`). The five participation emblems use distinct
flag, calendar, hourglass, return-arrow and compass motifs. Three scientific
emblems use orbit, book/lens and graduation cap motifs. Earned cards have
gold borders and textual state; pending cards retain their design with
reduced emphasis; scientific cards are grayscale with a lock and explicit
prerequisites. Colors are not the only signal. No rarity or tier system.

`m4_gallery.py` renders a responsive, self-contained offline HTML snapshot
from the actual `ParticipationReport`. English LTR is the default;
Persian RTL remains an explicit option. Both are supported, using system fonts, device light/dark preference, and reduced
motion styling. The hero, collection, progress summary and weekly target
follow the chosen composition. The original MVP did not implement decorative XP, Level, streak or
additional navigation mockups. Optional cosmetic XP and Level are now
available through [private progression](M4_PRIVATE_PROGRESSION.md);
no additional streak or navigation screens are implied. Counts are earned participation awards
out of the five available; the three scientific awards remain separately
locked. Weekly goal status follows the actual target rather than fictional
numbers. No confetti, alerts, coercive streaks, remote profile or telemetry.

The HTML exposes the actual counts, dates (ISO Gregorian), criteria and tags,
not raw response text, learner ID, event ID, source paths or content digests.
It has an offline restrictive content-security policy, no script, no external
assets, no network requests and no form actions. This is a private local
export; progress and dates can still reveal personal activity. Do not share
a real learner export without consent.

## Local usage

After completing V2 practice, close other clients and use an existing,
checkpointed V2 learner file. Use the same exact content, catalog, review
and audit pins as the interactive pilot and rubric expansion:

```bash
uv run python -m english_exam.m4_gallery \
  --content /private/content.sqlite3 --content-sha256 CONTENT_SHA256 \
  --catalog /private/rubrics.json --catalog-sha256 CATALOG_SHA256 \
  --learner-db /private/learner-v2.sqlite3 --learner-id local-pilot \
  --review-sha256 REVIEW_SHA256 --audit-sha256 AUDIT_SHA256 \
  --zone 0=Asia/Tehran --weekly-target 5 --language en \
  --output /private/gallery.html
```

Choose the IANA zone explicitly; preserve existing zone history using repeated
`--zone UTC_EPOCH=IANA_ZONE` in chronological order. Replace all placeholder
paths and pins with the actual private values. English is the default; use
`--language fa` for an optional Persian export or `--no-weekly-goal` to opt out.
Append `--xp` to explicitly include cosmetic participation XP and Level;
`--no-xp` or neither flag leaves XP off. Open the resulting file locally in a browser.
Use a fresh output filename: exclusive file creation deliberately rejects
overwrite, including any input file. The exporter checks the existing V2
schema, opens the original SQLite file read-only, and backs it up into a
private temporary directory for evaluation. It does not initialize or
migrate the original or create a missing learner file. Close other writers;
the exporter is not a concurrency or malicious-input sandbox.

## Verification and limits

- 84 targeted local tests passed: 8 gallery/art tests plus 76 previous
  achievement, rubric extension, pilot and practice tests (Python 3.13.5).
  Tests exercise actual synthetic store reports, state, locale, goals off,
  vector integrity, privacy, no overwrite, missing/old learner rejection,
  invalid pin/zone/sidecar, and original input byte preservation.
- All three new Python files matched the locally tested Git blob hashes
  before CI formatting fixes. Baseline achievement and test modules
  matched merged Git blobs.
- Synthetic gallery HTML rendered in Chromium with both languages, both
  color preferences and widths 1440, 768 and 390 CSS pixels (12 cases).
  Eight badge cards and no horizontal overflow in each. Direct file URL
  screenshot failed in this environment; the same HTML bytes were rendered
  with browser set_content. This is a layout smoke, not complete browser,
  assistive-technology or accessibility certification. Solid theme text
  contrast checks were above 4.5:1; no full gradient/pixel contrast audit.
- Local Ruff and locked Python 3.12 environment unavailable. Require
  source-independent tests, lint, formatting and lock verification in CI.
  No real owner learner file was used for this milestone.

Next: optional terminal integration and personal quests/best comparisons
with bounded opportunities, then refine the reference's illustration
quality and evaluate usability. No scheduler, evidence rules, database
schema, gates, Android, multiplayer or publishing changes. #96 remains
deferred and D-010 unchanged. #97 remains open.
