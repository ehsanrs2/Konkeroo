# Chronological surface vocabulary priority benchmark

Tracking #152, parent #95. Follows merged #151, main
`a91c48a50bb7a4c9e70a2b7df8a615c7068e72b9`. This is a retrospective corpus
coverage comparison, not a learner queue policy or evaluation of learning.

## Design

Use original SHA-256-pinned source stems, options and passages, counting
each passage once, with the surface profiler's tokenizer and integrity
checks. Development 1391–1401; validation 1402–1403; retrospective test
1404–1405. All six policies and four budgets (50, 100, 250, 500 surface
types) are fixed before the local comparison; both evaluation splits use
the same development-only ranking, with no refitting or weight tuning.
No all-year cluster, semantic, family, phrase or theme labels used in
ranking. Full-corpus surface profile is only used for source validation
and a document count check. Report actual years; reject empty splits or
out-of-range years. This corpus has already been inspected for prior
work, so the split is not a genuinely unseen prospective exam test.

For each development surface form, let f be total occurrence count,
r the number of development years in which it occurs, q the distinct
direct (year, question) identities in stems/options, o its Vocabulary
and Cloze option occurrence count, and ro its option year range.
Compare descending lexicographic score tuples:

- Frequency: (f).
- Year range: (r, f).
- Dispersion-adjusted frequency: (f * (1 - DP), f), where DP is half the
  sum over development years of absolute differences between a form's
  relative frequency distribution and the relative token volume of each
  year. Compare the equivalent exact integer numerator
  2*T*f - sum(abs(f_y*T - T_y*f)), with T total token count, T_y yearly
  token count and f_y form count in that year. This is one proposed
  dispersion adjustment, not a validated teaching formula.
- Direct question range: (q, f). This is a surface proxy, NOT the
  existing adaptive-v1 policy using curated concept links and learner state.
- Exam option frequency: (o, f).
- Exam option year range: (ro, o, f).

Final ties use ascending surface spelling. All policies rank the same
development vocabulary; option policies fall back to overall frequency
when option evidence is zero. No confirmed-correct label or
answer-critical span is inferred. No lemmatization or sense assignment.
Two scopes: all forms and sensitivity excluding the pre-existing fixed
FUNCTION hint list in m4_lexical_profile.py on both development and
evaluation counts. The list is a coarse engineering policy, not POS
annotation, not a complete content-word filter, not evidence that these
forms should be removed from learning. Keep discourse markers. The
fixed list originated during earlier all-year project work, so even this
sensitivity analysis is retrospective.

Output aggregate-only counts: selected types, covered tokens and distinct
types, denominators, and coverage ceiling using every available
development type. Targets: all source tokens, passages, Vocabulary/Cloze
options combined, Vocabulary options alone. Counts overlap across targets.
For empty targets, percentage is undefined. No ranked word list, source
text, private learner data, or predicted score in the output.

## Actual private run

Content digest `5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a`.
Integrity and foreign key checks pass. Local surface and lexical modules
matched Git blobs 6fcdc1e632dd85bc51ecc0d78eb10eaba2f622c1 and
08f806e0ffd165e1de64c5f2dddb6b79b9d61d75. Two runs produced byte-identical
aggregate JSON; content unchanged. 1,641 development documents, 252 each
validation and test. 4,026 development types, 3,985 after the fixed hint
exclusion. Private aggregate output:
`konkeroo_priority_benchmark_private_v1.json` (72,174 bytes),
SHA-256 `015573aefd13e9f93efa964730af879d6e3aade38bbf47c3d726be864a927b4c`.

Top-500 token coverage in the without-function-hints sensitivity:

| Policy | Validation all | Test all | Test passages | Test Vocab/Cloze options |
| --- | ---: | ---: | ---: | ---: |
| Frequency | 46.47% | 47.96% | 49.73% | 27.36% |
| Year range | 49.29% | 48.69% | 49.73% | 30.19% |
| Dispersion-adjusted | 49.01% | 48.19% | 49.45% | 30.19% |
| Direct question range | 45.78% | 45.84% | 46.61% | 24.53% |
| Exam option frequency | 16.32% | 15.07% | 16.94% | 16.98% |
| Exam option year range | 16.32% | 15.07% | 16.94% | 16.98% |

All test target denominators after exclusion: 2,177 tokens overall,
1,092 in passages, 106 in Vocabulary/Cloze options, 56 in Vocabulary
options. The all-forms top-500 year-range policy covers 64.15% of all
test tokens, including function hints; not comparable as a mastery
metric with the filtered result. The filtered development-vocabulary
ceiling for all test tokens is 1,676/2,177 (76.99%), and for Vocabulary
options 24/56 (42.86%). The remaining 32 Vocabulary option occurrences
are unseen exact surface types in development, not necessarily unknown
lemmas or meanings. Even option-only prioritization cannot cover them.
For Vocabulary-only options the option-frequency policy at budget 500
covers 8/56 validation occurrences and 5/56 test occurrences, versus
2/56 and 3/56 for raw frequency. No single policy dominates all budgets
and targets. Year range and dispersion look promising for overall
coverage; option presence alone is a poor general ranking. Differences
are small in some targets, and the samples are small. No significance,
causality, learning efficiency, comprehension or score claim. Do not
fit weights to these test results and then call the same split unseen.

## Reproduction

```bash
uv run python -m english_exam.m4_priority_benchmark \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --output /private/konkeroo_priority_benchmark_private_v1.json
```

Choose a fresh private output path. Sorted JSON with LF, exclusive
creation, POSIX mode 0600. Use a private parent and appropriate OS
permissions; discard incomplete output after I/O errors. Synthetic
tests cover scores, tie breaks, split isolation, invalid years, empty
partitions, original source checks, pin mismatch, deterministic
aggregate output and no overwrite. No new dependencies.

## Next steps

A separate explicitly reviewed mapping between lexical features and
eligible unit identities is needed before comparing with adaptive-v1
or changing the new-item queue. Preserve the due-first policy and
unresolved-sense/gated cases. Consider balanced option/general corpus
features and a documented rare/high-importance route; evaluate against
new material and compare time-matched learning and delayed recall/transfer.
Do not declare a winning teaching method on this coverage comparison
alone. Contextual POS/sense, reviewed thematic/phrase mapping and
unresolved high-importance vocabulary remain open. No changes to
practice, learner state, schema, XP, scheduler or 105 gates.
Private V2-to-V3 continuity smoke still pending. #96 deferred,
D-010 unchanged, #95 and #97 open.
