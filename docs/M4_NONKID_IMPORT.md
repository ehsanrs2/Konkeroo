# Nonkid private candidate import (R1)

Refs #187. OEWN R1's independent local source audit reported success.
This next stage captures the existing Nonkid CSV without downloading a newer
weekly revision or merging meanings into OEWN.

## Input and output

- Source: `nonkid-simple-definitions-5000-20261208.csv`, outside Git.
- SHA-256: `a53e1d2c9bfdc852730681e574ec163462d5c1ff5a63d89a76ee70ec1f1309fa`.
- Size: 1,380,019 bytes; 5,000 rows, 5,000 unique lookup headwords.
- Revision: content digest, not a publisher release ID.
- Exact retrieval timestamp, ETag and Last-Modified: unknown.
- Output: deterministic UTF-8 JSON, schema `nonkid-private-candidates-v1`,
  exclusively published with mode 0600 under a private directory.

JSON is sufficient for this bounded snapshot; do not extend or modify the
OEWN database. Preserve all seven CSV fields and row order; rank becomes
an integer. Preserve original spelling, POS strings, definitions, examples
and URLs without rewriting. Reject invalid UTF-8, malformed CSV, missing
or extra fields, duplicate lookup headwords, non-contiguous ranks or
unexpected row count. The CLI pins the original bytes. No semantic mapping
or example acceptance is performed by import.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git pull --ff-only
uv sync --locked --dev
uv run --locked --no-sync python -m english_exam.m4_nonkid_import \
  --source "$HOME/konkeroo-private/sources/nonkid/nonkid-simple-definitions-5000-20261208.csv" \
  --output "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json"
sha256sum "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json"
stat -c '%a %s %n' "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json"
```

The importer refuses to overwrite an existing output. Keep the existing
snapshot unchanged. Do not commit the generated JSON.

## Gates

- Synthetic tests and source-independent CI.
- Real local import and separate comparison of all 5,000 CSV rows with the
  JSON, including original text fields and source rank.
- Source publisher declares CC BY 4.0; retain Nonkid attribution. The
  wordfreq upstream version/configuration is unknown and rank provenance
  requires redistribution review. The output is UNVERIFIED, not an
  approved supplemental sense catalog.
- AI-assisted definitions are reported by Nonkid to be grounded in OEWN.
  These sources do not constitute independent semantic agreement.
- Subsequent headword/POS overlap is descriptive; sense equivalence,
  Persian explanations, context sentences, affix analysis and educational
  approval remain separate. Exam frequency and external rank must remain
  separate features.
- No learner state, scheduler, grading, XP, eligibility or release changes.
