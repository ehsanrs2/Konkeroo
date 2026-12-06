# Context lesson expansion authoring packet

Tracking #177, parent #95. Follows the V2 priority decision (#176).
Preserve adaptive-v1; the source-count ordering below is an authoring
work order only, not a change to learner selection.

The read-only tool pins the private content snapshot, complete unit
lexical profile and existing lesson bank. It checks matching revisions,
eligibility in both unit and prompt tables, exact identity/cluster/prompt
metadata for candidate vocabulary, confirmed source anchors and original
gloss. Existing lesson revisions are excluded. Already represented
target spellings are deferred, not merged or counted as learned.
It selects at most 20 uncovered distinct exact-label candidates in
descending existing source-association count, breaking ties by identity.
Only a validated stem/option anchor is accepted. A source occurrence
does not establish the correct answer or contextual sense.

The packet reports all eligible dispositions, including existing lesson,
outside scope, unobserved, ambiguous/unlinked, non-surface label, target
already represented, no valid anchor among inspected candidates and
deferred batch limit. Candidates after the limit are not anchor-checked.
Missing lexical features do not imply low importance or a permanent
exclusion. Multiword, sense-ambiguous and other non-exact-label content
need separate review rather than guessed examples.

The private output includes source stem text and the selected anchor
reference and span, original concept gloss and exact unit identity.
It is an authoring input, not a lesson. No POS, morphology, translation
or sentence is automatically authored. The original source may be
unsuitable for teaching. Review sense and POS, author two natural
distinct contexts with Persian translations, record valid morphology
or unresolved status, and submit an expanded review to the existing
context-bank validator. Preserve the prior accepted/provisional rows
without silent edits; a new bank and follow-up review require new pins.
Do not treat structural validation as independent linguistic approval.

Run from the repo with actual local paths and a fresh output:

```bash
uv run python -m english_exam.m4_context_authoring \
  --content /private/konkeroo_m4_sense_reviewed.sqlite3 \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --unit-profile /private/konkeroo_unit_lexical_candidates_private_v1.json \
  --unit-profile-sha256 f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7 \
  --bank /private/konkeroo_context_lesson_bank_private_v1.json \
  --bank-sha256 b7bcef69853e01bfcde4bcbb5d91d6afdc121d98de3993a9774f0e2a771b8e55 \
  --limit 20 \
  --output /private/konkeroo_context_authoring_packet_v1.json
```

Trusted pinned inputs only. Output is exclusive, deterministic UTF-8
JSON with POSIX mode 0600; use a private parent directory and discard
partial output on I/O failure. No private source text or artifacts in
Git. Synthetic tests only; actual packet generation and independent
semantic review remain pending. No runtime, grading, scheduler, XP,
schema, release or eligibility changes.
