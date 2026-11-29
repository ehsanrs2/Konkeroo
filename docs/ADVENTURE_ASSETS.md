# Konkeroo Adventure asset library v1

Tracking #122. Owner decision, 2026-11-29: use the uploaded
`assets.zip` as the authoritative visual material in future Konkeroo design
and track it in Git. English is the primary interface language.

## Intake verification

- Original archive SHA-256:
  `3da3ceea52abb536944af3c3e2b9f1aec317e1efe3ab6b82c78f4421827b47a3`.
- ZIP CRC check passed. All 110 non-directory files were preserved
  byte for byte, including 106 decodable PNGs and four upstream metadata files.
- 100 PNGs contain non-opaque alpha pixels; six are opaque.
- The supplied historical manifest describes 98 assets. Only 60 records
  match actual file SHA-256 values in this upload. Do not treat the
  missing versions as delivered, or discard the alternate artwork.
- A regenerated manifest records original archive member, categorized
  path, bytes, SHA-256, upstream hash match, and PNG dimensions/mode/alpha extrema.
  Its SHA-256 is `779a45adea8486a64d454bb755c5947279d3bc2a1b30bef31b4bc083b17abc46`.
- The original historical manifests and notes are retained in `upstream/`.
  They are provenance, not the current integrity authority.

## Pending binary import

The chat GitHub connection can write text but cannot transfer this local
39 MB binary collection directly. A complete Git bundle has been prepared
and independently fetched and checked out into a fresh local repository;
all 110 file SHA-256 checks passed after checkout. The bundle contains
one root asset-import commit:

`e6ce6863ea77a04207dc2cd0706aaa9d37760581`

Bundle filename: `konkeroo-adventure-assets-v1.bundle` (39,041,461 bytes).
Bundle SHA-256:
`7f42c1a19e88d8f9dc2f6263522d6eba29b18d4714523b9323ee9a00df142a8b`.

**This documentation alone is not the asset import.** Obtain the actual
bundle from the owner conversation. On a clean local Konkeroo checkout:

```bash
git fetch origin
git switch --track origin/feat/adventure-assets-v1
git bundle verify /path/to/konkeroo-adventure-assets-v1.bundle
git fetch /path/to/konkeroo-adventure-assets-v1.bundle refs/heads/adventure-assets-v1
git cherry-pick FETCH_HEAD
git push origin feat/adventure-assets-v1
```

If the branch already exists locally, switch to it instead of creating it.
Replace the bundle path with the actual saved path. Do not merge this draft
until the binary files and regenerated manifest are present and checked.
The cherry-picked commit will have a different commit SHA; its asset bytes
must remain identical. No changes to Git LFS policy for exam sources.

## Library contract

The intended path is `assets/adventure/v1/`, separate from exam source
material. Categories:

| Category | PNG files |
| --- | ---: |
| branding | 4 |
| mascots | 8 |
| achievements/unlocked and locked | 8 |
| rewards | 13 |
| icons | 12 |
| components | 21 |
| environment | 16 |
| decorations | 14 |
| backgrounds | 2 |
| references | 8 |

The four upstream text/JSON files, new manifest and README are additional.
Use the English wordmark and kangaroo brand mark separately, with actual
English text. The Persian combined logo/tagline are optional reference
variants. Use the actual eight supplied achievement images, including the
locked artwork, without implying scientific unlocks.

Key paths relative to the version root:

- `branding/logo-kangaroo.png` and `branding/logo-wordmark.png`
- `mascots/mascot-profile.png`, `mascot-star.png`,
  `mascot-explorer.png`, `mascot-moonlight.png` (within mascots)
- `achievements/unlocked/badge-first-step.png`,
  `badge-steady-learner.png`, `badge-review-ranger.png`,
  `badge-comeback.png`, `badge-word-explorer.png` (same directory)
- `achievements/locked/badge-memory-keeper-locked.png`,
  `badge-context-detective-locked.png`, `badge-exam-ready-locked.png`
  (same directory)
- `backgrounds/world-background-16x9.png`
- `rewards/`, `icons/`, `components/`, `environment/`, `decorations/`.

Reference sheets and catalog images in `references/` are not live UI.
Some panel and reward PNGs show fixed controls or numbers; use these as
visual references and use live accessible controls and actual state for
all labels, progress, counts, levels and dates. Preserve native aspect
ratio, alpha and original bytes. Review contrast and mobile rendering.
Do not assume graphic availability validates a reward rule. No XP
adoption, scheduler changes, scientific unlocks, learner exports or
Android implementation are included in this import.

Next: after verified binary import, integrate supplied PNGs into the
existing English-first Adventure gallery and paired preview, preserving
offline use, data isolation and accessibility. Keep SVG MVP intact
until the actual replacement is implemented and tested.
