# OEWN 2025 private lexical import contract

Status: implementation specification, not a released vocabulary or learning
catalog. Follows the local OEWN/Nonkid source register and the 2026-12-08
local schema audits.

## Verified input

- Source ID: `oewn-core-2025`
- Release: `2025-edition`
- Tag commit: `dc343f2683279ecbb13fab4e2fd778d7b162d287`
- Archive: `english-wordnet-2025-json.zip`
- Expected SHA-256:
  `7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51`
- Declared license: CC BY 4.0 for OEWN contributions, with underlying
  Princeton WordNet terms; retain both upstream notices and attribution.
- Local audit: 128,009 lemmas, 135,969 lexical entries, 185,129 senses,
  107,519 synsets. These are distinct counts: "word" in release metadata
  may refer to lexical entries, not unique lemma spellings.

The local archive digest and ZIP integrity were checked by the owner. The
deep audit found zero duplicate Sense IDs, zero missing Sense-to-Synset
references, zero unreferenced Synsets, zero invalid targets among the
audited relation families, zero malformed relation lists, zero self
references, zero duplicate relation targets, and zero Sense/Synset POS
mismatches. These are structural findings, not semantic approval.

## Identity and normalization

1. Preserve each lemma exactly as supplied.
2. A lexical entry is identified by the deterministic composite
   `(lemma, source_pos)`. OEWN does not supply a separate lexical-entry ID.
   If an opaque ID is needed, derive it from a versioned, unambiguous
   encoding of those two fields and label it as importer-generated.
3. Preserve `source_pos` verbatim. Do not collapse entries such as
   `n-1` and `n-2`, `v-1` and `v-2`, or `a-1` and `a-2`.
4. Derive `normalized_pos` only as a secondary field:
   `n*` -> `noun`; `v*` -> `verb`; `a*` and `s` -> `adjective`;
   `r` -> `adverb`. Retain the exact source value and reject unknown
   codes rather than silently guessing.
5. `s` is retained as source POS and additionally marked as adjective
   satellite. It is not rewritten to `a`.
6. Sense IDs and Synset IDs are authoritative source identifiers. Never
   regenerate them or merge Sense records based on gloss similarity.
7. Forms and pronunciations belong to the lexical entry, not to an
   individual Sense. Preserve all form strings and complete pronunciation
   objects, including `variety`.
8. Sense relations target Sense IDs. Synset relations target Synset IDs.
   Keep these namespaces distinct.

## Private SQLite sidecar

Use a separate private SQLite artifact; do not modify the reviewed exam
corpus, learner database, or runtime catalog. Suggested normalized tables:

- `source_manifest`: source ID, release/tag commit, archive digest,
  license/attribution text, importer schema version.
- `lemma`: exact lemma and a conservative lookup key.
- `lexical_entry`: generated entry ID, lemma, exact source POS,
  normalized POS, raw JSON.
- `lexical_form`: entry ID, ordinal, exact form.
- `pronunciation`: entry ID, ordinal, exact value, variety, raw JSON.
- `sense`: exact Sense ID, entry ID, Synset ID, raw JSON.
- `sense_relation`: source Sense ID, relation name, ordinal, target Sense ID.
- `synset`: exact Synset ID, source POS, normalized POS, raw JSON.
- `synset_definition`: Synset ID, ordinal, exact definition string.
- `synset_example`: Synset ID, ordinal, optional plain text, raw JSON.
- `synset_member`: Synset ID, ordinal, exact member string.
- `synset_relation`: source Synset ID, relation name, ordinal,
  target Synset ID.
- `synset_metadata`: preserve non-relational fields such as ILI, Wikidata,
  source annotations and attributes without coercing them into relations.

Keep raw JSON for entry, Sense, Synset, pronunciation and structured
example records so unmodeled upstream fields are not lost. Do not infer
relations from substrings or lemma similarity.

## Validation gates

- Verify the exact archive SHA-256 before parsing.
- Verify ZIP CRC and expected JSON member inventory.
- Parse every expected entry and Synset file; reject duplicate IDs.
- Validate every Sense's Synset target and every recognized relation target
  against the correct ID namespace.
- Validate POS compatibility, allowing adjective/satellite compatibility.
- Preserve unknown fields in raw JSON; unknown POS codes are a hard error.
- Recompute counts and require the audited counts above for this pinned
  release. Report count mismatches rather than silently continuing.
- Run SQLite `integrity_check` and `foreign_key_check`.
- Make the output exclusive-created with mode 0600; never overwrite a prior
  artifact. Use a fresh private output path.
- Write a deterministic manifest with input digest, schema version, counts,
  validation results and attribution. No source data or extracted corpus
  content is committed to Git.

## Scope boundary

This import is a private lexical reference sidecar only. It does not create
Konkeroo learning units, select exam vocabulary, translate meanings, author
sentences, rank adaptive queues, transfer mastery, or change scheduler,
grading, XP, eligibility gates or release behavior.

Nonkid remains a separate source and import. Its rank, definitions, main
meaning, example and URL must not be merged into OEWN fields. Nonkid's
definitions are reported as OEWN-grounded, not independent corroboration.
Cross-source mappings require separate POS- and Sense-aware review.

## Exit criteria

- [ ] Importer and synthetic tests merged.
- [ ] Pinned local archive imported to a fresh private SQLite artifact.
- [ ] All count, relation, integrity and permission checks pass.
- [ ] Attribution and upstream license notices are retained locally.
- [ ] Independent spot-checks of homographs, multiple POS, forms,
      pronunciations, examples and relation directions are complete.
- [ ] No runtime or learner-facing behavior changed.
