# Private reviewed affix candidates

Tracking #160, parent #95. Follows merged #159, main
`a84691fd40fe09da9c247c404617cc2456db7854`. Owner reported successful local execution
of the integrated context/morphology demo on 2026-12-05.
That is owner-confirmed functional smoke, not independently observed
browser behavior, complete usability acceptance or learning efficacy.

## Contract

This is a bounded assistant-provisional review of explicit immediate
derivational relations, not automatic morphological segmentation.
A pattern records position, spelling, function in English and Persian,
and reviewed members with lexical base, written base and explanation.
Separate affix functions or spelling variants where appropriate.
Reconstruct the exact written form, including explicitly recorded base
spelling changes; the check does not establish linguistic correctness.
Require exact observed forms, unique pattern IDs and disjoint selected
forms, and positive internally consistent role/year counts. A lexical
base need not occur in the corpus; report that absence explicitly.
One reviewed immediate step per form in this version. No recursive
analysis, automatic affix detection, root etymology or productive
generalization inferred by the program.

Each pattern reports distinct bases, observed bases, summed member
surface occurrences, role counts and union year range. These are
descriptive measures of the selected review, NOT complete affix
frequency, corpus productivity or contextual morpheme/POS/sense
frequency. Base occurrences are not added; repeated years are counted
once. Related forms may appear in earlier family reviews; do not sum
across sidecars. No teaching rank, learning-unit or mastery transfer.

## Private local run

Verified both nested archive CRCs, original content SHA-256, SQLite
integrity and foreign keys, and lexical profile SHA-256. Inspected up
to two actual stored source-document samples per selected form and
independently recounted each selected form with the original tokenizer.
All counts matched. Single-word options and incomplete exam sentences
are only evidence of occurrence, not approved teaching sentences.
No full occurrence adjudication or independent morphological review.
Seventeen purposively selected patterns, eight prefix and nine suffix
patterns, 78 distinct forms, 208 surface occurrences. The selected
sample does not exhaust the corpus. Some bases are not observed.
Do not infer affixes from matching substrings (e.g. re- in real or
mis- in mission); opaque or unresolved analyses remain separate.

| Aggregate | Count |
| --- | ---: |
| Prefix patterns | 8 |
| Suffix patterns | 9 |
| Selected forms | 78 |
| Selected-form occurrences | 208 |

Two local runs of module blob dcbe14ee3f99a72d74842c6f5993896aea68fe54
with the existing pinned loader behavior produced byte-identical JSON;
input snapshot, profile and review digests unchanged. No real learner
file used. Keep all private rows outside Git.

- Lexical candidate profile SHA-256:
  `7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50`.
- konkeroo_affix_review_private_v1.json (20,105 bytes):
  `88be1a14f04ced4c588b7a0071cc31d12711b89bf3c2951f1acd737c7e5ddda2`.
- konkeroo_affix_candidates_private_v1.json (31,675 bytes):
  `21c9111a167a8000cdd6b3016fba2f96450888a084e530c98eaa86b9c4709a80`.

```bash
uv run python -m english_exam.m4_affix_profile \
  --profile /private/konkeroo_lexical_candidates_private_v1.json \
  --profile-sha256 7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50 \
  --review /private/konkeroo_affix_review_private_v1.json \
  --review-sha256 88be1a14f04ced4c588b7a0071cc31d12711b89bf3c2951f1acd737c7e5ddda2 \
  --output /private/konkeroo_affix_candidates_private_v1.json
```

Use actual private paths and a fresh output. Exclusive UTF-8 sorted
JSON with LF and POSIX mode 0600; use private parent and appropriate
OS permissions. Discard incomplete output after I/O errors. Trusted
local inputs only. Synthetic tests validate explicit reconstruction,
base absence, exact counts, duplicate/overlap and pin rejection,
determinism and exclusive output.

Next: pinned context-first lessons for existing eligible unit revisions,
with reviewed sentence provenance, sense/POS, optional validated
morphology and distinct recall/transfer examples. Expand the affix
curriculum through reviewed forms and counterexamples rather than
extrapolating frequency. Owner usability and independent content
review, priority shadow comparison and V2-to-V3 continuity smoke
remain separate. No runtime, grading, learner DB, XP, scheduler,
105 gates, #96 or D-010 changes. #95 and #97 open.
