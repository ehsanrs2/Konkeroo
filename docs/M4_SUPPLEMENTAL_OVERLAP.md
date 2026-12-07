# Offline supplemental headword overlap audit

Refs #187 and [504 source research](M4_SUPPLEMENTAL_504_VOCABULARY.md).
The tool is source-neutral, read-only and descriptive. It imports no
learning units, does not fetch external websites, and cannot certify a
source license. The 504 list and its textbook sentences are not included.

## Input format

Supply a privately retained headword inventory for which local analysis
is appropriate. Example with three independently selected illustrative
words, not a textbook excerpt:

```json
{
  "version": "supplemental-headwords-v1",
  "source_id": "illustrative-local-list",
  "revision": "1",
  "rights_status": "UNVERIFIED",
  "headwords": ["refill", "repaint", "rebuild"]
}
```

Record source identity, revision and declared rights status
(UNVERIFIED or LOCAL_ANALYSIS_REVIEWED); the latter is a caller
declaration, not permission verified by software. Retain the source
and its rights evidence privately. Only distinct single tokens are
accepted after case and curly-apostrophe normalization; repeated
tokens, phrases, surrounding whitespace and punctuation fail.
Hyphenated tokens and contractions follow the existing corpus tokenizer.

The tool pins source bytes, content and bank; recomputes the original
lexical and unit profiles and checks their documented digests.
It uses exact review/audit mappings and both eligibility flags,
including eligible unobserved and ambiguous vocabulary labels.
Existing bank identity and coverage are checked against the pinned
unit profile. The bank must already have passed the context validator.
No learner history is accessed. Source frequency comes from the
original corpus profile, never from the supplemental inventory.

## Run locally

Replace source path, its independently calculated SHA-256 and the
fresh output path. R1 is shown because it is owner-installed;
use the R2 bank and its documented pin only once installed and verified.

```bash
root="$HOME/konkeroo-private"
uv run --dev python -m english_exam.m4_supplemental_overlap \
  --content "$root/corpus/konkeroo_m4_sense_reviewed.sqlite3" \
  --content-sha256 5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a \
  --review-sha256 e130c0f33a10fb73ffc205621520ded991fb71095c9bace3d3f292cb27eeb68b \
  --audit-sha256 22dd735066d96c1843bd09102fde8342d463f08e032968f690d86b7ea370a158 \
  --lexical-profile-sha256 7cff06c9a7a32e1a22daec4853b175ec03939ae2a6d0a39f3fdef9d9f28bae50 \
  --unit-profile-sha256 f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7 \
  --bank "$root/contextual/konkeroo_context_lesson_bank_private_rebuild_r1.json" \
  --bank-sha256 aa7855a83eee4021c99a31f1144603f81c242a7acb874808a56c011d90892808 \
  --source /private/authorized-headwords.json \
  --source-sha256 <source-digest> \
  --output "$root/evaluation/supplemental-overlap-01.json"
```

Output is deterministic aggregate JSON with input pins and source
metadata, no headword list, original sentences, glosses or learner
records. It separates observed types, occurrences, year range,
stem/option/passage overlap (not disjoint), eligible labels, unit
revisions, multiple-cluster labels, exact lexical candidates, bank
targets and four mutually exclusive observed/eligible partitions.
Observed-and-eligible outside bank is a spelling-level comparison,
not proof of a teachable sense or a ready-to-author unit.
Unobserved words can still be useful; no automatic ranking.
No automatic import, scheduler, grading, XP, schema or release change.

Exclusive output mode 0600; use a private directory and fresh filename.
Synthetic tests cover exact counts, multiple clusters, gates, duplicate
and malformed sources, digest/mapping failures, deterministic and
exclusive output. Real installed-validator reproduction of the earlier
504 descriptive research remains pending. Rights and semantic review
remain separate; keep #187 open for subsequent catalog and context work.
