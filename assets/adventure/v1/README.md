# Konkeroo Adventure — owner asset library v1

This version preserves every file from the owner-provided assets.zip, byte for byte.
Paths are categorized; `manifest.json` maps each path to its original archive member,
SHA-256, byte count and image metadata. `upstream/` preserves the supplied notes and
manifests as historical references; they are not the integrity authority for this ZIP.
The original archive has 110 files, including 106 PNGs. Only 60 of 98 upstream manifest
records match exact bytes in this delivery. Do not silently substitute absent variants.

Use the PNGs in `achievements/`, `mascots/`, `branding/`, `backgrounds/`, `environment/`,
`decorations/`, `icons/`, `components/` and `rewards/` as the owner-approved Adventure
art source. `references/` contains composition/sheet previews, not live UI components.
The default interface is English: combine `branding/logo-kangaroo.png` with
`branding/logo-wordmark.png` and live English text. Keep Persian logo variants for
explicit Persian exports only. Preserve aspect ratio and alpha, use actual text and
accessible controls, and render live progress, dates and status from existing engines.
Some graphics depict fixed level numbers, streaks and rewards; their availability is
not authorization to activate those mechanics. No learner data or source exam media.
Do not overwrite this version; add a reviewed new version for revised artwork.
