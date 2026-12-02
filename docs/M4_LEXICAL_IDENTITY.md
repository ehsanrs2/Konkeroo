# Reviewed noun inflection candidates

Tracking #144, parent #95. Follows merged #143, main
`d289b9224643e41382ece5af75ec98343ff6fd6c`. This is a bounded first lexical-identity stage,
not a complete lemmatizer or contextual POS/sense tagger.

The private review sidecar pins the exact lexical candidate profile,
marks its status ASSISTANT_PROVISIONAL, and explicitly lists base/plural
candidate pairs with review notes. Both forms must exist in the source;
regular plural spelling is a structural check only, not a way of
automatically inferring a relation. Overlapping pairs are rejected.
Do not collapse different parts of speech, derivations or senses.
Review sampled actual stored exam contexts of both forms; not every
occurrence has been POS- or sense-adjudicated. For example, a form may
also function as a verb. No automatic transfer of cluster links or
mastery from the base to another form. The original source rows,
categories, mappings and learner state remain unchanged.

The read-only profiler `m4_lexical_identity` combines the two surface
counts, role counts and year counts, and reports the union year range.
Combined surface frequency is NOT verified lemma/POS/sense frequency.
Do not add document or question ranges because the sets can overlap.
The output is a separate relation profile and does not replace the
original lexical candidate file. Pins supplied by the caller assume
trusted local artifacts, not a malicious JSON sandbox. No automatic
stemming, ranking, eligibility, schema, scheduler or XP changes.

## Private local run

Verified private lexical candidate profile SHA-256, content snapshot
SHA-256, SQLite integrity and foreign keys. Sampled stored contexts
for both forms of 16 regular noun plural candidate pairs, emphasizing
frequent unresolved technical/academic forms. These cover 32 surface
types and 895 of 24,724 occurrences (3.62%). The rest remain unchanged;
this is not completeness or measured tagging accuracy. Two local runs
were byte-identical; input hashes unchanged. No real learner file used.

| Private file | SHA-256 |
| --- | --- |
| lexical candidates V1 (retain) | `7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50` |
| konkeroo_noun_inflection_review_private_v1.json | `cedea0bd1e2ed1e757d9201e92c7475ba88b6ab25b79578edc5c656ebb3373f8` |
| konkeroo_lexical_identity_private_v1.json | `0a33fe1659ec85d522da7a78c37224b8badcea8a87c9f2baf095b09d573d4434` |

Both new private files are delivered outside Git. To reproduce using
fresh private output paths:

```bash
uv run python -m english_exam.m4_lexical_identity \
  --profile /private/konkeroo_lexical_candidates_private_v1.json \
  --profile-sha256 7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50 \
  --review /private/konkeroo_noun_inflection_review_private_v1.json \
  --review-sha256 cedea0bd1e2ed1e757d9201e92c7475ba88b6ab25b79578edc5c656ebb3373f8 \
  --output /private/konkeroo_lexical_identity_private_v1.json
```

Output is deterministic sorted JSON with LF, exclusive creation and
POSIX mode 0600. Use a private parent directory and suitable OS ACLs;
discard incomplete files after I/O errors. CI synthetic tests cover
group counts, year union, absence of inherited identity, review/pin
validation, duplicate/overlap rejection, unchanged input bytes and
exclusive deterministic output. Next: context-level POS/sense review,
verb/irregular inflections, distinct derivational links and phrases.
No evidence of learning gain or automatic mastery. Private revision
continuity smoke still pending. All 105 gates, #96 deferral, D-010,
#95 and #97 unchanged.
