# M4 Adventure PNG user interface

Tracking #124, parent #97. Baseline merged #121 and #123, main
`9c8bfd3a90ee121795acd4489874d629154ff5ab`.
The supplied Adventure library is the authoritative material, not a
prompt for recreating the artwork. English remains the default.

## Implemented

`m4_adventure_art.py` validates the exact v1 manifest SHA-256 and
the size and SHA-256 of every selected PNG before embedding its
original bytes in a data URL. Only explicitly mapped assets can be
loaded; the HTML does not include local paths, private learner data,
or remote URLs. The new art version is `adventure-png-v1`.

The gallery uses the five supplied participation badges and three
supplied locked badges, the English wordmark and kangaroo brand mark,
the star mascot, profile portrait, trophy, calendar, blank fantasy
banner and world background (16 images). The responsive layout places
the profile, collection and goal/quest panels together on desktop and
stacks them on small screens. Light/dark preference and optional
Persian RTL export remain supported. The XP/no-XP fictional preview
uses ten of the same original images. Both use a restrictive content
security policy allowing only embedded image data and inline styles;
there is no script or network dependency.

The source PNGs are not modified, cropped, or recompressed. CSS may
crop the visible background/banner to fit the viewport; intrinsic
dimensions and transparent foreground art remain intact. Decorative
images have empty alt text and are hidden from assistive technology;
the brand has an accessible name, and actual status and criteria
remain HTML text. Progress bars remain native, labelled controls.
No rasterized XP numbers, level-5 shield, streak panels, or reference
screenshots are used as live state. Pending badges have reduced
emphasis, locked badges retain the supplied locked artwork, and
all statuses remain explicit text. This is a closer implementation
of the design reference, not a pixel-identical clone.

Existing `m4_badge_art.py` remains as historical MVP artwork; it is
not an automatic fallback for missing PNGs.

## Usage and packaging

Run the existing pinned gallery and preview commands from an editable
checkout. The default root is the checkout's
`assets/adventure/v1/`. For a standalone installed wheel (assets are
not bundled into it), supply the verified library explicitly:

```bash
--assets-dir /path/to/assets/adventure/v1
```

The same optional flag works for the gallery and the fictional XP
preview. Missing or altered selected assets or an altered manifest
cause export failure, not silent substitution. The offline output is
larger (several MB) because it embeds unmodified PNG bytes; this
deliberately prioritizes fidelity and provenance. A future optimized
delivery variant must retain source identity and be separately tested.
Existing output files are never overwritten.

## Verification and limits

Tests verify all 110 original files against the pinned manifest,
decode the actual embedded HTML image bytes and compare their hashes
and dimensions, compare paired preview image identities, and exercise
missing/corrupt artwork with no output creation. Prior gallery,
quest, personal-best and synthetic preview tests continue to enforce
actual state and privacy. No real learner file is used. CI runs the
locked Python 3.12 suite, lint, formatting and lock verification.

The real gallery still has no XP or levels. The paired preview is
fictional only, and the explicit usability and owner-feedback gate
in M4_XP_PREVIEW.md remains in force. No scheduler, evidence rules,
scientific unlocks, content gates, schema, Android or publishing
changes. #96 remains deferred, D-010 unchanged, and #97 open.
Next: private MVP and paired-preview feedback before deciding
whether to adopt live opt-in progression.
