# Private lexical candidate profile

Tracking #142, parent #95. Follows merged #141, main
`d5190326693f4ef05fdb6ef2aeccc50e12df393d`. This is a conservative first-pass
type-level classification, not a POS tagger, contextual sense analysis,
vocabulary ranking or new learning-unit generator.

## Contract

Recompute the existing pinned surface profile with unchanged source
counts, then read the same content bytes in query-only memory SQLite.
Require exact coverage of eligible unit identities by the supplied
sense-review and audit mapping; missing or duplicate matches fail.
Link a surface type only to exact single-token labels of eligible
vocabulary MEANING_RECALL clusters (lowercase, curly apostrophe
normalization). Do not split multiword or POS-qualified labels, infer
a lemma, assign occurrence-level senses, or use gated-only units as
candidates. Multiple provisional clusters do not prove distinct senses.

The small general-English lists are proposed engineering hints, not
an exhaustive or empirically validated stopword list. Priority order:
ambiguous listed forms or multiple clusters; collisions of function
or logical hints with a cluster; logical candidate; function candidate;
single eligible vocabulary cluster content candidate; unclassified.
Logical hints are independently retained for some ambiguous forms.
No form is removed, and none of these categories determines whether
a word should be taught. Acronyms, names, ordinary function forms
and lexical uses can share a lowercase surface type.
Unclassified is not low priority; many important technical terms lack
an exact current unit label and must be reviewed. No source answer
authority or confirmed-correct role is inferred.

Output retains all original token rows and denominators, plus category,
candidate cluster IDs, logical hint, version and mapping pins, and
aggregate category type/occurrence counts. It contains private lexical
records; keep it outside Git. Existing learner/content schemas, gates,
scheduler, XP and ranking are unchanged.

## Private local run

Verified input content SHA-256, SQLite integrity and foreign keys;
verified previous surface profile SHA-256 and exact equality of all
4,708 original token rows with the new profile's retained fields.
Both executions produced byte-identical output. Input content hash
unchanged.

| Candidate category | Types | Occurrences |
| --- | ---: | ---: |
| Content candidate | 483 | 991 |
| Function candidate | 41 | 7,435 |
| Logical candidate | 20 | 235 |
| Ambiguous | 105 | 3,319 |
| Unclassified | 4,059 | 12,744 |
| Total | 4,708 | 24,724 |

489 surface forms have exact eligible vocabulary cluster label links;
483 are content candidates and six ambiguous. 38 forms carry logical
hints (including 18 ambiguous). These are descriptive counts, not
measured classification accuracy, independent lexical review, or
numbers of meanings. The 797 eligible and 105 gated units remain
unchanged. No real learner file used.

Private output: `konkeroo_lexical_candidates_private_v1.json`,
1,981,052 bytes, SHA-256
`7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50`.

Use a fresh private output path:

```bash
uv run python -m english_exam.m4_lexical_profile \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --output /private/konkeroo_lexical_candidates_private_v1.json
```

As in the surface profiler, output is exclusive, deterministic, mode
0600 on POSIX; use private parent and appropriate OS permissions.
Trusted local snapshot only, not a malicious-input sandbox. Output may
be incomplete on I/O failure; do not reuse partial output.
CI uses original synthetic fixtures. Next: review high-frequency
unclassified and ambiguous forms in context, establish lemma/POS/sense
and multiword mappings with explicit unresolved cases. No automatic
stopword deletion or ranking yet. Private V2-to-V3 continuity smoke
remains pending. #96 deferred, D-010 unchanged, #95 and #97 open.
