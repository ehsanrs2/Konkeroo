# Private affix curriculum authoring inventory

Tracking #170, parent #95. Follows merged #169. This read-only
inventory connects the existing pinned provisional affix profile and
context bank, not a curriculum approved for learner use.

The candidate work order sorts by descending selected year range,
distinct reviewed bases, selected surface occurrences, and then
ascending stable pattern ID. These counts describe the selected
review, not complete morpheme frequency, productivity, semantic
transparency, learning utility or evidence of improved retention.
The order is a development heuristic, not a runtime teaching rank.
Every linked lesson retains its exact unit revision; multiple units
for a single target are not merged and do not increase corpus support.
Patterns with no linked context lesson, unresolved lessons and the
number of eligible units without a context lesson remain explicit.
The inventory checks profile/bank pins and snapshot alignment, totals,
target spans and exact affix-step records against the profile.
Trusted pinned inputs only; no independent semantic verification.

Run with the original private artifacts and a fresh output:

```bash
uv run python -m english_exam.m4_affix_curriculum \
  --profile /private/konkeroo_affix_candidates_private_v1.json \
  --profile-sha256 21c9111a167a8000cdd6b3016fba2f96450888a084e530c98eaa86b9c4709a80 \
  --bank /private/konkeroo_context_lesson_bank_private_v1.json \
  --bank-sha256 b7bcef69853e01bfcde4bcbb5d91d6afdc121d98de3993a9774f0e2a771b8e55 \
  --output /private/konkeroo_affix_curriculum_inventory_private_v1.json
```

The output contains private reviewed member records and linked lesson
sentences; keep it outside Git, with private parent permissions and
appropriate OS access control. Exclusive creation with POSIX mode 0600;
discard partial output after I/O errors. The bank's documented
counts suggest 17 selected patterns, 7 affix-linked units, 3 unresolved
units and 787 eligible units without lessons; the actual inventory has
not been run in this session because the private inputs were unavailable.

Next: author and independently review distinct transfer probes using
the exact unit and pattern identities and all bank contexts, then
validate with preview v3. Separately develop affix lessons with
multiple transparent examples and counterexamples; do not treat
unresolved cases as affix-free or infer mastery. Existing eligibility,
grading, learner storage, scheduler, XP, schema and publication
restrictions remain unchanged. Synthetic regression tests and full
locked CI required.
