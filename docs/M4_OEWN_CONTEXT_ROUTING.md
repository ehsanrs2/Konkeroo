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
