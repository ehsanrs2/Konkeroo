# Reviewed verb and derivational family candidates

Tracking #146, parent #95. Follows merged #145, main
`7a8ffce091c28be56a3c09a9de5cdf1ee1a8910f`. Separate extension to M4_LEXICAL_IDENTITY.md.
The noun pair review remains unchanged.

## Contract

The private review sidecar pins the lexical candidate profile and
lists explicitly selected verb-base families and relation labels:
regular_inflection, irregular_inflection, derivational_candidate.
These are type-level provisional candidate links, not contextual
POS/sense assignments or a morphology parser. A participle or other
form may have a nominal/adjectival/independent use. A related lexical
family can include nontransparent morphological relationships.
No spelling heuristic establishes semantic correctness. The loader
trusts the reviewed relation labels, checking structure, pins,
known surface forms, disjoint families within this file and positive
consistent role/year counts. The existing noun profile can overlap
these forms, so the two profile totals must not be added.

Only base and candidate inflection surface occurrences are aggregated
into inflection counts, role counts and union year range. Derivational
members have their own individual counts, excluded from that aggregate.
Covered surface totals describe the scope of review, not a lemma's
frequency. No summed document/question ranges, transitive grouping,
cluster inheritance, automatic learning unit creation, mastery transfer,
new ranking policy or runtime practice changes.

## Local private run

Verified original content and lexical profile digests, SQLite integrity
and foreign keys. Sampled stored stems/options/passages for selected
forms and independently recounted each selected form with the original
tokenization policy. All counts matched the profile. No full occurrence
adjudication or independent linguistic validation. Existing noun review
retained. Two local runs of the new module were byte-identical; input
profile and review hashes remained unchanged.

| Measure | Count |
| --- | ---: |
| Families | 18 |
| Regular candidate links | 31 |
| Irregular candidate links | 10 |
| Derivational candidate links | 17 |
| Distinct covered surface types | 76 |
| Covered surface occurrences | 797 |

Private files, retained outside Git:

- Lexical candidate profile SHA-256:
  `7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50`.
- konkeroo_verb_family_review_private_v1.json (9,573 bytes):
  `207ba5bf16da01419a5fc51f4f602fc3cb6a2c8e0fb4f1e5dc2ee11f44e04601`.
- konkeroo_word_families_private_v1.json (19,143 bytes):
  `1085a4cb25b692cef9afbaf8e13097518b63aa46bc726a97f649d2cf2a94e85a`.

Run with actual private paths and a fresh output:

```bash
uv run python -m english_exam.m4_word_families \
  --profile /private/konkeroo_lexical_candidates_private_v1.json \
  --profile-sha256 7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50 \
  --review /private/konkeroo_verb_family_review_private_v1.json \
  --review-sha256 207ba5bf16da01419a5fc51f4f602fc3cb6a2c8e0fb4f1e5dc2ee11f44e04601 \
  --output /private/konkeroo_word_families_private_v1.json
```

JSON sorted with LF, exclusive creation, mode 0600 on POSIX. Use a
private parent and appropriate OS ACLs; discard incomplete output after
I/O failure. Trusted pinned inputs only, not a hostile-input sandbox.
CI uses original synthetic fixtures, no private word rows. Next:
context-level POS/sense and collocation/phrase evidence, followed by
thematic relations and comparative ranking evaluation. Do not wait
for exhaustive morphology to investigate other features, but leave
unresolved identities explicit. Private V2-to-V3 continuity smoke
remains pending. #96, D-010, #95, #97 and 105 gates unchanged.
