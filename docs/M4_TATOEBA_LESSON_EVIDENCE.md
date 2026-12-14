# Tatoeba provisional lesson evidence R1

Refs #187, #209, #210. The affix ledger has 62 authored draft lessons
and 57 distinct headwords (49 proposed OEWN IDs, 13 null).
These are not accepted supplemental catalog Senses. Do not set a
source rights flag to LOCAL_ANALYSIS_REVIEWED merely to run extraction.

The separate research-only adapter reuses the existing Tatoeba
pair scanner (unchanged catalog input contract and output schema).
Match headword spelling to all corresponding draft lesson IDs,
including the grammar draft and source-gap glosses. Every result
retains a null selected lesson and needs bilingual/meaning review.
A missing pair does not disqualify an authored lesson.

Use the four previously acquired pinned archives. Search only the
caller-supplied private archive directory for the documented archive
names, including both CC0 filename spellings; select only an exact
SHA-256 match. No download or overwrite. The actual release date is
unconfirmed, and the archive hashes identify the capture.
Use English eng and Persian pes, based on the earlier owner-reported
language scan. Require an original English sentence, direct Persian
translation lineage and link, exact unique target in a complete
sentence, and the existing conservative license/author checks.
The scanner preserves sentence IDs, contributor usernames, URLs,
modification dates and individual licenses. The five-per-headword
cap and sentence ID ordering are diagnostic, not a quality rank.

The R1 ledger remains UNVERIFIED. The output version is
tatoeba-provisional-lesson-evidence-v1, with candidate_lesson_ids
rather than candidate_sense_ids. It is not accepted by the existing
supplemental catalog sentence review contract. No automatic catalog
creation, rights promotion, lesson adoption or runtime changes.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git -c http.version=HTTP/1.1 pull --ff-only
uv sync --locked --dev
root="$HOME/konkeroo-private"
uv run --locked --no-sync python -m english_exam.m4_tatoeba_lesson_evidence \
  --ledger "$root/artifacts/oewn-affix-review-ledger-r1.json" \
  --archive-root "$root" \
  --output "$root/artifacts/tatoeba-provisional-lesson-evidence-r1.json"
```

Expected marker: TATOEBA_PROVISIONAL_LESSON_EVIDENCE_R1_COMPLETE.
Verify the exact ledger and archive hashes before/after, write
exclusive private output mode 0600. Share the output privately
for actual review; do not commit it. The scanner reads large local
archives and builds an in-memory index; the full real run is pending.
The source attribution and rights conditions still require review.
No efficacy or semantic approval claim.
