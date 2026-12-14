# Contextual review routing and affix candidates R1

Refs #187, #204 and #205. This private sidecar consumes the pinned
full derivation output, existing R1 affix profile and the pinned exam
and OEWN SQLite snapshots. The diagnostic review found grammatical,
orthographic and casefold collisions. A candidate may have multiple
review routes; no automatic deletion, curriculum inclusion, ranking,
contextual POS or Sense assignment is made.

## Routing

Retain every surface identity and original count; the parent digest
binds the full unchanged evidence. Routes derive from existing
category/logical hints, lexical entry multiplicity, source forms,
regular hypotheses, apostrophe/hyphen spelling and morphology
evidence. Grammar and logical hints are review queues, not proven
contextual classifications. Casefold-only matches and regular
hypotheses with differing base spelling are flagged, not deleted.
A source gap is not evidence that the word lacks a meaning.
Membership counts overlap and do not measure verified vocabulary.

## New affix hypotheses

The 17 existing pattern IDs remain unchanged. The two proposals
critic + -ize and disrupt + -ive are not members of the complete
existing 70-form profile (checked against the pinned R1 archive).
An eighteenth proposal-only pattern, -ize, is added to the candidate
policy, not to the existing profile. Each pattern has explicit
restricted POS-pair hypotheses. These are engineering filters, not
exhaustive linguistic rules.

For new observed forms, require an exact-spelling DIRECT entry.
Inspect incident one-hop OEWN derivation edges with an exact derived
lemma and a Sense from that direct entry. Test both endpoint
orientations; keep the actual edge indices and IDs, not inferred
direction of word formation. Require exact prefix/suffix reconstruction
or the bounded suffix spelling alternatives final-e deletion and
consonant+y to i. No recursive segmentation or root inference.
Existing profile forms are excluded from new proposals, not from review.

For prefixes only, allow a separate weaker observed-spelling/POS
hypothesis where both base and form have exact DIRECT entries in
the corpus. This allows candidate negative prefixes even without a
derivation edge. It is not semantic evidence; false positives are
expected. Suffixes require an actual Sense edge. A Sense edge plus
matching spelling is still not sufficient for acceptance. Keep distinct
base/POS/pattern proposals, all associated edge evidence and direct
Sense IDs. Unobserved bases may occur via an edge. No hypothesis-only
or casefold-only entry seeds. No automatic expansion of the reviewed
affix profile or the supplemental morphology sidecar.

Review packets select one highest-count candidate per pattern and
evidence tier (deterministic ties), plus the two earlier proposals if
present. Include original-case excerpts (up to two occurrences per
stem/option/passage role, up to 150 characters either side), source
identifiers, document digests and exact offsets, and OEWN definitions
for the associated Sense IDs. Bare options and clipped excerpts may
not resolve context. This is diagnostic sampling, not an accuracy
estimate. No frequency weights or source rank combination.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git -c http.version=HTTP/1.1 pull --ff-only
uv sync --locked --dev
```

```bash
uv run --locked --no-sync python -m english_exam.m4_oewn_context_routing \
  --derivation "$HOME/konkeroo-private/artifacts/oewn-derivation-evidence-r1.json" \
  --affix-profile "$HOME/konkeroo-private/morphology/konkeroo_affix_candidates_private_rebuild_r1.json" \
  --exam "$HOME/konkeroo-private/corpus/konkeroo_m4_sense_reviewed.sqlite3" \
  --oewn "$HOME/konkeroo-private/artifacts/oewn-core-2025-r1.sqlite3" \
  --output "$HOME/konkeroo-private/artifacts/oewn-context-routing-affix-r1.json"
```

Expected marker: OEWN_CONTEXT_ROUTING_AFFIX_R1_COMPLETE. All four
input hashes are checked before/after; databases are read-only and
checkpointed. Exclusive private output, mode 0600. Actual run pending.

Export bounded review packets only, with parent hash:

```bash
uv run --locked --no-sync python -c '
import hashlib, json
from pathlib import Path
from english_exam.m4_nonkid_import import write_private
root = Path.home() / "konkeroo-private" / "artifacts"
raw = (root / "oewn-context-routing-affix-r1.json").read_bytes()
data = json.loads(raw)
result = {
    "version": "oewn-context-routing-affix-review-packets-v1",
    "parent_sha256": hashlib.sha256(raw).hexdigest(),
    "source_sha256s": data["source_sha256s"],
    "status": data["status"],
    "rights_status": data["rights_status"],
    "counts": data["counts"],
    "review_packets": data["review_packets"],
}
write_private(root / "oewn-context-routing-affix-review-packets-r1.json", result)
print("AFFIX_REVIEW_PACKETS_R1_COMPLETE", len(result["review_packets"]))
'
```

Share the small packet JSON privately for actual bilingual morphology
review. No private source content committed. Rights UNVERIFIED.
No automatic lesson creation, catalog update, runtime ranking,
mastery sharing, scheduler, grading, XP or release changes.

## Real run and diagnostic review (2026-12-14)

#206 merged at 1d676e06c6a1bf7599fd536776479ecdf1613340. The owner
reported the successful full routing run: 195 hypotheses on 194
forms, 181 Sense-edge and 14 spelling/POS hypotheses. 13 diagnostic
packets, 4,708 original surfaces, 24,724 occurrences, 4,059 unclassified
route memberships. Overlapping route counts are not semantic labels.

Parent SHA-256 (from the uploaded packet declaration):
`f2e079213d307d204986d1c7e8fb42ff1729da4a7da6d7c05449fab7076ccb71`.
Uploaded packet SHA-256, independently computed (82,626 bytes):
`99b2cb2e3056398b7a176e4a9e972cae3fa21565081c8ee3bac43e17b46ef3ac`.
All 77 excerpt/document digests and target offsets checked against the
pinned exam snapshot; integrity and FK checks passed. The full parent
and OEWN bytes were not independently inspected in chat.

Private provisional review:
`oewn-affix-context-review-r1-provisional.json`, 51,403 bytes,
SHA-256 `1b837c65b5ee80e3dcbf6b720a472b806b2b1f0c68e9403579f0c91e4fce9558`.
13 structural decisions, 50 derived-form context decisions (15
provisional Sense proposals, seven insufficient contexts, 28
ambiguous/coverage-gap/grammar decisions), 27 base-context examples
inspected at aggregate level, 15 original bilingual study/practice
lesson drafts and 15 transfer exercises. No exact Sense accepted.
Not a catalog or approved affix membership. Digital's extracted
digit edge concerns fingers, not technology; the introduction and
disruptive edges do not resolve the intended contextual meanings.
Unlike is a contrast preposition in the sampled non-bare uses; no
adjectival Sense forced. Intuitive interface usage needs a distinct
instructional gloss. External dictionary checks support these usage
distinctions but do not validate OEWN IDs.

## Complete remaining packet export

Avoid repeated local runs for each review batch. The new exporter
uses the pinned parent, original diagnostic export, exam and OEWN
snapshots. Verify all four digests before/after, compare original
diagnostic packets with the parent's packets, and exclude only exact
(form, base, pattern, base POS, derived POS) identities. Export all
182 remaining hypotheses, ordered by original surface count and
identity (review order only), in batches of at most 24 within one
private JSON. Keep competing proposals on the same form. Reuse the
same context extraction and Sense definition functions. Fail closed
on missing source definitions or observed contexts. No approval or
profile mutation. Actual run pending.

```bash
uv run --locked --no-sync python -m english_exam.m4_oewn_affix_review_export \
  --parent "$HOME/konkeroo-private/artifacts/oewn-context-routing-affix-r1.json" \
  --diagnostic "$HOME/konkeroo-private/artifacts/oewn-context-routing-affix-review-packets-r1.json" \
  --exam "$HOME/konkeroo-private/corpus/konkeroo_m4_sense_reviewed.sqlite3" \
  --oewn "$HOME/konkeroo-private/artifacts/oewn-core-2025-r1.sqlite3" \
  --output "$HOME/konkeroo-private/artifacts/oewn-affix-remaining-review-packets-r1.json"
```

Expected marker: OEWN_AFFIX_REMAINING_REVIEW_PACKETS_R1_COMPLETE.
Share the one output privately, with digest. No further local
extraction per batch. Rights UNVERIFIED, no runtime changes.


## Full affix review ledger checkpoint (2026-12-14)

#207 merged at `67eefb036c87d54f5f864254fbff3bebf37733b0`.
Owner's export completed: 182 remaining proposals, 181 distinct forms,
eight batches. Uploaded export (863,976 bytes), independently hashed:
`0e2bbbb4c81125b7241bf92c8e1ca6b6316795deada8960dc621009e76d93fd9`.
All 182 identities are distinct and disjoint from the 13 diagnostic
identities; together 195 proposals, 194 distinct surface forms.
The pinned exam database independently reproduced the counts and
base-observed flags, 415 occurrences of distinct remaining forms,
and all 562 context excerpts (351 derived, 211 base), exact offsets,
source references and document digests. Integrity/FK checks passed.
Full parent and OEWN bytes were not independently available.

Private authored review `oewn-affix-remaining-review-r1-provisional.json`
(503,897 bytes), SHA-256:
`64ee76a696dcca4f66acc069aefa016a64a18e7617859d11eff614043173ab12`.
All 182 proposals received packet-level provisional decisions, not
occurrence-level Sense adjudications.

| Structural review | Proposals |
| --- | ---: |
| Transparent provisional | 125 |
| Lexicalized or restricted | 52 |
| Do not promote this analysis | 5 |

Context review: 96 contextual gloss supported, 41 multiple/ambiguous,
19 source Sense/edge gaps, 26 insufficient context. The five
do-not-promote analyses remain in the ledger: posit/position,
play/display, different/indifferent, digitalize/digitalization,
mercury/mercurial. These are restrictions on teaching the proposed
analysis, not deletion of words. E.g. execution has a relevant direct
computer Sense but the extracted derivation edges do not reach it;
digitalization's supplied definition concerns digitalis rather than
digital technology. Preserve source gaps as explicit nulls.

47 authored bilingual lesson drafts (40 proposed IDs from uploaded
direct candidate lists, seven null), and ten transfer exercises.
Combined private `oewn-affix-review-ledger-r1.json` (712,553 bytes),
SHA-256 `3591eb56ca9d04ca0aac62dcaee6ca77092637d98211afd5a9a56c79611de1b1`.
Includes all 195 original proposal identities and original review
records, 62 draft lessons (49 with proposed OEWN IDs, 13 null) and
25 transfer exercises. Structural checks: both review pins and parent
declarations match the two packet files, identity disjointness and
completeness, candidate fields and context refs, proposed Sense IDs
are present in the corresponding direct lists, unique lesson IDs,
exact target occurrence and distinct study/practice sentences.
Competing obligation analyses (obligate + ion, oblige + ation) remain
separate. No automatic morphology/semantic approval, no acceptance
of new affix members, no semantic deduplication or mastery transfer.
The diagnostic and remaining reviews differ in granularity; preserve
the original statuses rather than implying identical adjudication.
Bilingual lessons and transfer exercises are not independently
pedagogically validated. Rights UNVERIFIED; private files not
committed. No runtime, curriculum or publication change.

Next gates: a review-contract validator before any expansion of the
17-pattern/70-member profile; separately integrate 504 descriptive
overlap and contextual sentence evidence under the existing rights
and catalog gates. Neither source coverage nor provisional morphology
may become automatic ranking, learner-state sharing or eligibility.

## Private affix ledger validation gate

Refs #208. The validator `m4_oewn_affix_ledger` requires the five
exact R1 artifacts (combined ledger, two packet exports, two review
artifacts). It checks SHA-256 for each, unchanged parent/source pins,
review identity coverage and original records, context reference
and edge-index consistency, lesson projections, direct candidate
Sense membership, null selections, unique lesson IDs, target token
occurrence and distinct bilingual study/practice text, and transfer
links. Preserve both competing obligation proposals. The unlike
preposition/contrast phrase exercise has an explicit grammar exception;
no general phrase acceptance for word lessons. A validated ledger
is not an accepted morphology profile, a semantic review certificate,
a rights approval, or a catalog. Parent/OEWN source bytes are not
revalidated by this validator. It does not assess translation quality,
semantic accuracy or teaching efficacy.

A local equivalent implementation was run against the five actual
chat-retained private files: 195 proposal identities, 194 distinct
forms, one competing form, 62 draft lessons (49 non-null proposed
Sense IDs), 25 transfer exercises, zero selected Senses. No files
changed. The source-independent CI uses synthetic fixtures only.

Optional reproduction with all five files in one private directory:

```bash
uv run --locked --no-sync python -m english_exam.m4_oewn_affix_ledger \
  --directory "$HOME/konkeroo-private/artifacts"
```

Expected marker: OEWN_AFFIX_REVIEW_LEDGER_R1_VALIDATED_NOT_APPROVED.
This command is read-only and writes only aggregate counts to stdout.
No runtime or publication change. Keep the 17-pattern/70-member profile
unchanged until actual pedagogical and rights review. Next: descriptive
504 overlap with the original exam surface inventory and the new
provisional lesson evidence; no automatic curricular membership.
