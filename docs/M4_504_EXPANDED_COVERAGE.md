# Expanded 504 coverage audit R1

Refs #187 and #209. This is a private aggregate-only comparison,
not an import of textbook definitions, examples or content. Use
only the exact pinned Openjam 504 book headword layer (see
[M4 Openjam candidates](M4_OPENJAM_504_CANDIDATES.md)); retain the
UNVERIFIED rights status. No requirement to download the other
eight files for this descriptive audit. No redistribution of the
headword list or content.

Compare all 504 headword spellings with the pinned 4,708 exam
surface types and 24,724 occurrences, Nonkid 5,000, installed R1
contextual bank, and validated provisional affix ledger. The two
exclusive partitions have different denominators:

- 504 headwords: exact observed, additional attested base candidates,
  additional regular base hypotheses, no observed/form link.
- Exam surfaces: exact 504 spelling, attested form candidate,
  regular hypothesis, no link, in that precedence order.
  Counts belong to original surface rows; never consolidate them by
  proposed lemma. Also count exact Nonkid membership within each band.

Recorded form evidence must have exact source-form spelling and
an exact 504 lemma spelling; regular hypotheses must have an exact
proposed base spelling matching the candidate lemma. These are
conservative spelling checks, not contextual meaning approval.
The same 504 base may have many surface links; the base partition
counts it once. Compare provisional forms/bases/draft targets and
existing R1 targets separately; no mastery equivalence or promotion.
The earlier 141 exact surface types / 516 occurrences are a
required pinned baseline. The earlier eligible-unit overlap audit
remains separate; this tool does not recompute eligibility.

## Local execution after merge

Put the downloaded `oewn-affix-review-ledger-r1.json` unchanged in
`$HOME/konkeroo-private/artifacts`. If the pinned book file is not
present, download just that source to the private directory (do not
overwrite a previously acquired file):

```bash
root="$HOME/konkeroo-private"
mkdir -p "$root/sources/openjam"
book="$root/sources/openjam/504-words.json"
if [ ! -e "$book" ]; then
  curl -fL --retry 3 'https://raw.githubusercontent.com/amirj4m/openjam/e05622665494f18d414190b5f738dc1eb4b414fa/books/504-essential/words.json' \
    -o "$book"
fi
```

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git -c http.version=HTTP/1.1 pull --ff-only
uv sync --locked --dev
root="$HOME/konkeroo-private"
uv run --locked --no-sync python -m english_exam.m4_504_expanded_coverage \
  --book "$root/sources/openjam/504-words.json" \
  --coverage "$root/artifacts/oewn-exam-surface-coverage-r1.json" \
  --nonkid "$root/artifacts/nonkid-common-5000-r1.json" \
  --ledger "$root/artifacts/oewn-affix-review-ledger-r1.json" \
  --bank "$root/contextual/konkeroo_context_lesson_bank_private_rebuild_r1.json" \
  --output "$root/artifacts/504-expanded-coverage-r1.json"
```

Expected marker: EXPANDED_504_COVERAGE_R1_COMPLETE.
Verifies pinned Git blob identity and all private file SHA-256
values before/after; exclusive output mode 0600. Report aggregate
stdout and output digest only. First real run reported below. No new learning
units, release, rights clearance, ranking or learner-state changes.

## Owner-reported actual run (2026-12-14)

#210 merged at 83384c5535f3723c22b3dc9c748bc5bf7de10dc8.
Marker EXPANDED_504_COVERAGE_R1_COMPLETE. Output SHA-256
`004a65219f890dfa0b154a4a3a84dc8cb38c3dd41d5419dddb272f6d4e644cd0`.
Book SHA-256 `a469a20ba68679ef3790d38b42aa6bcd2f7054376c03d4146962e42e4224cd3b`.

| Exam surface partition | Types | Occurrences |
| --- | ---: | ---: |
| Exact 504 surface | 141 | 516 |
| Attested form candidate | 7 | 14 |
| Regular hypothesis | 102 | 241 |
| No 504 link | 4458 | 23953 |

504 headword partitions: 141 exact observed, one additional attested
base, 39 additional regular hypotheses, 323 without observed/form
link. 184 exact Nonkid members; six R1 bank targets; one provisional
affix draft target (outside R1); five affix proposal forms and 15
bases. These are aggregate owner-reported results, not an independent
file or semantic audit. Membership is not a teaching priority or
mastery link. 504 remains supplemental evidence, not the primary
curriculum. Rights UNVERIFIED.

Next: [Tatoeba provisional lesson evidence](M4_TATOEBA_LESSON_EVIDENCE.md)
for the authored drafts without promoting catalog or rights status.
