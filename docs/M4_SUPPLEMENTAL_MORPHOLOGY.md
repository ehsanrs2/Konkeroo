# Supplemental morphology sidecar V1

Follows merged #190 and the [supplemental sense catalog](M4_SUPPLEMENTAL_CATALOG.md).
This private sidecar attaches one explicitly reviewed immediate prefix or
suffix step to each supplemental sense. It is not a parser, etymology
database, recursive root analyzer or learning-unit importer.

## Review contract

The sidecar consumes the exact bytes of:
- a validated supplemental sense catalog;
- an affix profile built from the same exam snapshot; and
- a separate morphology review bound to both SHA-256 digests.

Every catalog sense must have exactly one review entry. An entry is
either:

- `reviewed_step`: an exact existing affix pattern and member form,
  explicit base POS, derived POS, Persian base meaning and review note;
- `unresolved`: one of `NOT_REVIEWED`,
  `NOT_IN_REVIEWED_PROFILE` or `AMBIGUOUS_ANALYSIS`.

Unresolved does not mean affix-free. No substring heuristic is used.
The selected profile member supplies the reviewed base, written base,
affix spelling, position, affix meanings, corpus surface count and
base-observed flag. The review supplies base/derived POS and the
base meaning. Derived POS must match the supplemental sense POS.
The output includes exact affix and written-base character spans,
including explicit spelling changes already recorded in the reviewed
profile. One immediate step per sense only. No recursion, compounding,
conversion, etymology or productive generalization is inferred.

Example review:

```json
{
  "version": "supplemental-morphology-review-v1",
  "status": "ASSISTANT_PROVISIONAL",
  "catalog_sha256": "<catalog file digest>",
  "affix_profile_sha256": "<affix profile file digest>",
  "entries": [
    {
      "sense_id": "rebuild-verb",
      "status": "reviewed_step",
      "pattern_id": "prefix-re",
      "base_pos": "Verb",
      "derived_pos": "Verb",
      "base_meaning_fa": "ساختن",
      "review_note": "Meaning and derivational relation checked."
    },
    {
      "sense_id": "plant-living",
      "status": "unresolved",
      "reason": "NOT_IN_REVIEWED_PROFILE"
    }
  ]
}
```

All catalog sense IDs must occur once. Pattern membership and spelling
are validated against the pinned affix profile; a correct substring
alone is not enough. This is still assistant-provisional content:
software cannot independently establish morphological or semantic
correctness, and local source rights remain a separate requirement.

## Local use

Use actual private paths and calculate the digest of each exact file.
The morphology review must be authored after the catalog and profile
files are fixed. Choose a fresh private output path.

```bash
uv run --dev python -m english_exam.m4_supplemental_morphology \
  --catalog /private/supplemental-catalog.json \
  --catalog-sha256 CATALOG_SHA256 \
  --affix-profile /private/konkeroo_affix_candidates_private_rebuild_r1.json \
  --affix-profile-sha256 AFFIX_PROFILE_SHA256 \
  --review /private/supplemental-morphology-review.json \
  --review-sha256 REVIEW_SHA256 \
  --output /private/supplemental-morphology-sidecar.json
```

The output is deterministic, aggregate-counted and exclusive-created
with POSIX mode 0600. Keep inputs and outputs outside Git with private
directory permissions. Synthetic tests cover prefix and suffix spans,
explicit unresolved states, full review coverage, duplicate identities,
POS compatibility, exact reviewed profile membership, source pins,
determinism and output permissions.

No 504 words, textbook sentences, licensed sentence data or owner
private artifacts are included in the repository. No new learning units,
scheduler, mastery sharing, grading, XP, learner DB, eligibility gates,
schema or release behavior changes. Actual 504 morphology authoring and
independent bilingual/morphological review remain pending.
