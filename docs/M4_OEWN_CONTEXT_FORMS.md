# OEWN contextual form and phrase candidates R1

Refs #187. The first 12 lexical review packets exposed an important
limitation of direct headword/POS matching: a surface spelling can
be both an independently listed adjective and a verbal inflection.
A phrase can also have a meaning that is not established by the
component word's Sense.

## Scope and evidence tiers

The initial executable targets the pinned 12 packets and their 59
sampled contexts, not all 4,708 exam surface types. It uses two private
inputs: the R1 packet JSON and the audited OEWN R1 SQLite sidecar.
Neither is modified. Both input digests are checked before and after
lookup. The SQLite database is opened read-only and checkpointed.

For each packet word the lookup keeps all distinct entry IDs and all
their Sense/Synset IDs and definitions. Evidence categories coexist:

- DIRECT: casefold lookup of the lemma, with exact spelling flag.
- OEWN_FORM: reverse lookup of the lexical_form table, with original
  source form and exact spelling flag. This is entry-level evidence,
  not proof of the contextual Sense or tense.
- REGULAR_HYPOTHESIS: conservative English suffix reversals (-s/-es/-ies,
  -ed/-ied, -ing, silent e restoration, selected doubling and ie/y
  changes), retained only if the resulting lemma and proposed POS exist
  in OEWN. These are hypotheses; existence of a dictionary lemma does
  not prove morphological validity. False positives are expected.
  No derivational prefix/suffix segmentation is inferred.

For each sampled context use the exact exported target offset and
enumerate contiguous 2–5 token windows, not crossing punctuation.
Keep exact OEWN multiword lemma candidates plus three explicit
templates: make sure, take place, and make one's way (possessive
pronouns and specified inflected verb forms). Record original span,
lookup expression, evidence type and any matching entry/Sense IDs.
A template without a dictionary entry remains visible. Templates
can also match unrelated uses and are not semantic acceptance.

Limitations: ASCII English token pattern with internal apostrophes
and hyphens; no general discontinuous expressions, contextual POS
tagging, general irregular-form generation, adjective comparatives,
or sense disambiguation. Casefold lookup is not identity. Exact
multiword lookup depends on upstream spelling. A missing candidate is
not proof that no analysis exists. Counts apply only to these packets
and sampled contexts; they are not corpus-wide coverage estimates.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git pull --ff-only
uv sync --locked --dev
```

```bash
uv run --locked --no-sync python -m english_exam.m4_oewn_context_forms \
  --packets "$HOME/konkeroo-private/artifacts/lexical-review-packets-r1.json" \
  --oewn "$HOME/konkeroo-private/artifacts/oewn-core-2025-r1.sqlite3" \
  --output "$HOME/konkeroo-private/artifacts/oewn-context-form-candidates-r1.json"
```

Expected completion marker: OEWN_CONTEXT_FORM_CANDIDATES_R1_COMPLETE.
Report counts and SHA-256; keep the output private. The JSON is written
exclusively with mode 0600. It is not a supplemental sense catalog.
The next review gate compares the proposed form and phrase candidates
with the actual contexts, including unresolved cases, before expanding
to the full exam corpus. No source text committed, no new learning
units, no semantic equivalence, no mastery transfer, no scheduler,
grading, XP, eligibility or publication changes. Rights UNVERIFIED.

## Validation

Synthetic tests cover direct and reverse-form coexistence, POS-specific
regular hypotheses, casefold collisions, absent candidates, token span
boundaries, three phrase templates including missing dictionary entries,
target offset mismatch and unreviewed output. The real private run
remains pending until performed by the owner.
