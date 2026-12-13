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
and checkpointed. Output is exclusive and private (0600). Real run
pending.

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
