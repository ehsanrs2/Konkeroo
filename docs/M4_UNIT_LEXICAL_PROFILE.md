# Private unit-level lexical feature candidates

Tracking #154, parent #95. Follows merged #153, main
`3ada867c2faabbac4bc3ce366d4c8fb4e3c28041`. Bridges descriptive corpus
features to exact eligible unit revisions, without changing runtime ranking.

## Contract

Recompute the pinned lexical profile from the immutable content and
mapping pins; verify the SHA-256 of its canonical JSON against the
previously retained lexical profile pin. Read the same pinned content
bytes in query-only memory SQLite. Use the existing adaptive catalog
join conditions and require the exact sorted identity coverage of the
eligible prompt view, with both prompt and unit eligibility. Reject
duplicate/incomplete mapping and invalid source count or prompt.
Retain existing artifact/unit/cluster identities, prompt digest, kind,
unit type and curated source count.

For vocabulary MEANING_RECALL only, normalize the existing cluster
label by the surface policy (lowercase, curly apostrophe normalization).
Require an exact single surface token, an observed lexical profile row,
content_candidate category and exactly one candidate cluster matching
this unit. Attach the unchanged surface feature row only when all
conditions hold. Other eligible units retain explicit null features
with one reason: outside_scope, non_surface_label, unobserved_surface,
or ambiguous_or_unlinked. This is a conservative mechanical type-level
candidate join against existing provisional cluster labels, NOT a new
contextual POS/sense adjudication. An exact label can still have multiple
meanings in actual occurrences. Repeated eligible unit revisions may
share the same surface features; do not sum them as independent evidence.
No features for gated units; no new units, learner data, scoring, or
runtime ranking. Missing features are not zero importance. Any future
policy must retain a baseline fallback and review ambiguity and rare
important terms. Multiword, thematic, derivational and unresolved
surface-to-sense links remain separate work.

## Actual private run

Verified original snapshot and prior lexical profile digests; SQLite
integrity and foreign keys passed. Existing local surface and lexical
module Git blobs matched 6fcdc1e632dd85bc51ecc0d78eb10eaba2f622c1 and
08f806e0ffd165e1de64c5f2dddb6b79b9d61d75. The new local module
matched Git blob 62018aed8ce6678669a78c5bc3cdb4f512c26ad3.
Two executions produced byte-identical JSON, with unchanged input
content digest. No learner file used.

| Status | Eligible revisions |
| --- | ---: |
| Exact label candidate | 513 |
| Outside scope | 242 |
| Unobserved surface | 15 |
| Non-surface label | 14 |
| Ambiguous or unlinked | 13 |
| Total | 797 |

513 linked revisions cover 483 distinct surface types; 284 revisions
have null surface features. These counts do not measure verified sense
accuracy or learning outcomes. 105 gated units remain excluded.
Output contains private lexical features and exact unit identifiers;
keep it outside Git:
`konkeroo_unit_lexical_candidates_private_v1.json` (663,033 bytes),
SHA-256 `f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7`.

## Reproduction

```bash
uv run python -m english_exam.m4_unit_lexical_profile \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --lexical-profile-sha256 7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50 \
  --output /private/konkeroo_unit_lexical_candidates_private_v1.json
```

Choose the actual private content path and a fresh output. Exclusive
creation, sorted UTF-8 JSON with LF, mode 0600 on POSIX. Use a private
parent directory and appropriate OS permissions. Discard incomplete
output after I/O errors. Trusted local inputs only. Synthetic tests
check feature eligibility, null reasons, exact prompt hash, duplicate
and incomplete mapping, invalid metadata, lexical pin, deterministic
output and no overwrite.

## Next steps

This all-year sidecar is for current descriptive exploration; it must
NOT be used as development-only input in a retrospective held-out
ranking benchmark. Existing concept labels/mappings may be informed
by all years. Compare a bounded candidate new-item policy with
adaptive-v1 in a separate shadow comparison using current full-corpus
metadata and identical learner-state inputs, without claiming exam
prediction or superior learning. Keep due reviews, eligibility,
deduplication and fallback behavior intact. Review ambiguous cases,
important unmapped vocabulary and future thematic tasks separately.
Owner review before optional runtime adoption; prospective delayed
recall and transfer require separate validation. Private V2-to-V3
continuity smoke still pending. No schema, scheduler, XP, gates, #96
or D-010 changes. #95 and #97 remain open.
