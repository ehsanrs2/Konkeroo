# OEWN derivation evidence R1

Refs #187 and #203. This stage is a private evidence inventory, not an
automatic morphological parser or supplemental curriculum. The 731
regular-hypothesis rows outside Nonkid must not be treated as confirmed
base-word links.

## Evidence contract

- Retain all 4,708 exam surface rows, original counts/roles/year
  distributions, candidate entries and source evidence.
- Seed the derivation graph only from DIRECT and OEWN_FORM entry
  candidates. These are source-supported lookups, not contextual Sense
  identifications. Hypothesis-only entries remain visible but do not
  seed graph expansion.
- Keep one-hop incoming/outgoing OEWN derivation edges incident on
  seed Senses. Store each original directed edge once, with source
  and target Sense IDs, lemmas, POS and ordinal. Do not invent reverse
  edges, propagate recursively, merge homographs or infer a common root.
- Join exact surface members from the existing pinned R1 affix profile
  (17 patterns, 70 forms) with original provisional review notes,
  written base, base-observed flag and affix span. Reconstruct the
  spelling and check the corpus counts. Do not extend an affix pattern
  by string similarity. Profile membership does not identify a Sense.
- Keep the two evidence kinds separate. A row having both does not
  establish that its affix member and a particular OEWN edge agree.
  A derivation relation is not proof of segmentation or direction of
  morphological formation. No prefix, suffix, meaning or learning-unit
  acceptance is inferred.
- Review sample: up to three highest-count and three deterministic
  SHA-256-selected remaining rows per exclusive coverage group, plus
  up to three additional exact prefix and suffix members each.
  At most 36 distinct rows. This diagnostic sample is not a statistical
  estimate of accuracy. Include at most eight edge previews per sample
  row with the full edge count; the full graph remains in the output.
  Contextual correctness requires the actual exam sentences later.

## Real run and sample review checkpoint (2026-12-13)

PR #204 merged at `29b22d9ac8a150151d981de3c5417bdc9e0cec5c`.
The owner-reported full run produced `OEWN_DERIVATION_EVIDENCE_R1_COMPLETE`,
output SHA-256 `57b57082b87e68f9462e1bdbdc7e00136f42ca4003f16480efeaf360d5942f1e`.
Counts: 4,708 surface types, 24,724 occurrences, 3,291 types with
source-supported candidate Senses, 2,185 types with derivation edges,
15,616 seed Senses, 7,305 seed Senses with edges, 18,484 unique directed
edges, 70 affix members, 61 types with both evidence kinds.
The full private output was not independently inspected in chat.

The uploaded sample (36 rows, 111,930 bytes, SHA-256
`eb32926c4b41de2856807dcafabfe89b7ae73afbba7c9d9529e3a9b3851f9518`)
contains 40 candidate entries, 15 high-frequency rows, 15 hash rows,
three prefix and three suffix rows. All 36 surface counts, role counts
and year counts (5,586 occurrences) were independently reproduced
from the pinned private exam snapshot in read-only mode; integrity and
foreign-key checks passed. Parent/source digest declarations agree with
the known pins, but the parent and OEWN bytes were not available for
independent revalidation. Six rows have truncated edge previews.
The sample is diagnostic, not representative.

A private `oewn-derivation-sample-review-r1-provisional.json`
(204,440 bytes, SHA-256
`d642e9638cde90b45671f5415d455abafd4286424a4da07fd768d179ecf90d46`)
contains 36 surface-level provisional linguistic reviews, 40 entry
reviews, 207 bounded source-context examples with offsets and document
digests, six existing affix lesson drafts and two new affix proposals
(critic + -ize, disrupt + -ive). No exact Sense selected. Context
examples are evidence, not individually adjudicated occurrence labels.
No profile or catalog was updated. Rights remain UNVERIFIED.

Findings: dictionary-checked regular reversals can confuse grammatical
forms with homographs (its -> IT; has -> HA). Direct casefold lookup
can also surface unrelated grammatical homographs (be/Be, are, in/In).
These are candidate-review flags, not deletion rules. I/i can refer to
pronouns, symbols, Roman numerals or parts of technical expressions.
The three unmatched forms the, of, to account for 3,211 of 6,495
unmatched occurrences. High frequency does not by itself imply a
content-word priority. Connectionless is a useful technical affix
example despite no candidate entry. Existing prefix members incorrect
and improper have edges to -ness nouns, not to their prefix bases;
unethical has no derivation edge in this output. Affix segmentation
and Sense-edge evidence must remain distinct.

Next: design a corpus-wide contextual review routing layer and bounded
affix candidate expansion. Preserve all original candidates and
frequencies, flag grammatical and orthographic ambiguities, do not
automatically promote casefold-only or hypothesis-only matches.
Require explicit base/derived POS, written-base spans and contextual
meaning before proposing new affix members. Review any new -ize/-ive
proposals against the complete existing profile before changing it.
Maintain a separate grammar/comprehension route, including logical
connectors, without automatically excluding any surface type.
No runtime ranking, learning units or mastery transfer.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git -c http.version=HTTP/1.1 pull --ff-only
uv sync --locked --dev
```

```bash
uv run --locked --no-sync python -m english_exam.m4_oewn_derivation \
  --coverage "$HOME/konkeroo-private/artifacts/oewn-exam-surface-coverage-r1.json" \
  --oewn "$HOME/konkeroo-private/artifacts/oewn-core-2025-r1.sqlite3" \
  --affix-profile "$HOME/konkeroo-private/morphology/konkeroo_affix_candidates_private_rebuild_r1.json" \
  --output "$HOME/konkeroo-private/artifacts/oewn-derivation-evidence-r1.json"
```

Expected: OEWN_DERIVATION_EVIDENCE_R1_COMPLETE. All three input
digests are pinned and checked before/after lookup; SQLite is read-only
and checkpointed. Output is exclusive and private (0600). First real run reported above.

To export only the bounded review sample from the full output:

```bash
uv run --locked --no-sync python -c '
import hashlib, json
from pathlib import Path
from english_exam.m4_nonkid_import import write_private
root = Path.home() / "konkeroo-private" / "artifacts"
raw = (root / "oewn-derivation-evidence-r1.json").read_bytes()
sample = json.loads(raw)["review_sample"]
sample["parent_sha256"] = hashlib.sha256(raw).hexdigest()
write_private(root / "oewn-derivation-review-sample-r1.json", sample)
print("DERIVATION_REVIEW_SAMPLE_R1_COMPLETE")
'
```

Share the small sample in the private review chat with output digest
and aggregate counts. No private source content committed. The
previous reviewed-step morphology sidecar contract remains unchanged.
No changes to curriculum, learning state, ranking, scheduler, grading,
XP, eligibility or release gates. Rights UNVERIFIED.
