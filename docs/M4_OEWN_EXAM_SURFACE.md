# OEWN exam surface coverage R1

Refs #187 and #202. The owner-reported 12-packet run completed. The
uploaded context candidate JSON (92,652 bytes, SHA-256
`191fdb8eba8094995a6164db3d926c5d7c056b0cecbb695e95b716d55e9cd211`)
was compared with the pinned packet and provisional review JSON in chat.
All 59 source refs, excerpt digests and target offsets matched. The
reverse-form table linked made to make and tried to try; the one
regular hypothesis duplicated the attested tried link. Twelve phrase
hits represent ten occurrences of six expressions; two occurrences
have both exact and template evidence. Five expressions have OEWN
entries, one template (make one's way) has none in the output.

A private review delta (22,276 bytes, SHA-256
`7b9abfb07e55b9a21cb5030125b58a6d0a0ea3b661d0f6f2357f861a0026a8b1`)
contains nine form context reviews, ten deduplicated phrase reviews,
one new base lesson draft and six expression drafts (three revisions
and three new). Five form contexts have ambiguous base Sense choices,
two have provisional try candidates, one is a multiword template
without an entry and one is an isolated option with insufficient
context. The previous fifteen lesson drafts remain unchanged.
The delta is not a catalog, owner-approved content or a runtime change.

## Full corpus surface inventory

The next step uses the audited OEWN R1 SQLite, pinned Nonkid R1 JSON,
and the existing pinned lexical profile of 4,708 surface types and
24,724 occurrences, without changing these files. All 2,600 types
outside Nonkid (12,535 occurrences) remain in the output. The tool
reuses direct, reverse form and dictionary-checked regular lookup
from #202. Each entry retains its original POS, Sense IDs, evidence
and any Nonkid headword rank. External ranks and exam surface features
are never aggregated into a common score or transferred to another
lemma.

For a disjoint count, assign each surface row in this order:

1. NONKID_SURFACE_MATCH
2. NONKID_BASE_OEWN_FORM_CANDIDATE
3. NONKID_BASE_REGULAR_HYPOTHESIS
4. OEWN_CANDIDATES_NO_NONKID_FORM_LINK
5. NO_OEWN_OR_NONKID_CANDIDATES

The status is descriptive evidence precedence, not a curriculum rank.
Rows in higher categories retain lower-category evidence. Rank
membership is spelling only, not Nonkid POS compatibility. Form links
are not contextually validated and regular reversals may yield false
positives. The output preserves every surface count, role, category
and year feature; no counts are consolidated by proposed lemma.
No automatic Sense, POS or mastery assignment, no derivation or
multiword corpus scan in this stage. No claim that all 2,600 types
are distinct lemmas or that this lookup measures vocabulary mastery.
Future review must sample each evidence group, including no matches,
before designing contextual disambiguation, family and affix analysis.

## Real full-corpus run (owner-reported, 2026-12-13)

PR #203 merged at `3982dfa6e7822d16e0b2212579f12f845314561a`.
The private run reported `OEWN_EXAM_SURFACE_COVERAGE_R1_COMPLETE`,
output `artifacts/oewn-exam-surface-coverage-r1.json`, SHA-256
`85423068f9de4ba5ef0bd01346b33c9ff777819842067d3cd6ec7e0fd8aff0c8`.

| Exclusive status | Types | Occurrences |
| --- | ---: | ---: |
| NONKID_SURFACE_MATCH | 2108 | 12189 |
| NONKID_BASE_OEWN_FORM_CANDIDATE | 62 | 778 |
| NONKID_BASE_REGULAR_HYPOTHESIS | 731 | 2333 |
| OEWN_CANDIDATES_NO_NONKID_FORM_LINK | 1393 | 2929 |
| NO_OEWN_OR_NONKID_CANDIDATES | 414 | 6495 |
| Total | 4708 | 24724 |

Nonexclusive lookup counts: DIRECT 3222 types, OEWN_FORM 160,
REGULAR_HYPOTHESIS 1536, multiple entry candidates 1835.
The 731 regular-hypothesis rows are not verified lemma matches.
The 414 no-match rows contribute 26.27% of exam occurrences; their
actual categories and contextual meanings remain to be examined.
The private output bytes have not been independently inspected in
chat. See [derivation evidence](M4_OEWN_DERIVATION.md) for the next
source-linked evidence and bounded review stage.

## Local execution after merge

```bash
cd "$HOME/project/My/English"
unset VIRTUAL_ENV
git -c http.version=HTTP/1.1 pull --ff-only
uv sync --locked --dev
```

```bash
uv run --locked --no-sync python -m english_exam.m4_oewn_exam_surface \
  --lexical "$HOME/konkeroo-private/lexical/konkeroo_lexical_candidates_private_v1.json" \
  --nonkid "$HOME/konkeroo-private/artifacts/nonkid-common-5000-r1.json" \
  --oewn "$HOME/konkeroo-private/artifacts/oewn-core-2025-r1.sqlite3" \
  --output "$HOME/konkeroo-private/artifacts/oewn-exam-surface-coverage-r1.json"
```

Expected marker: OEWN_EXAM_SURFACE_COVERAGE_R1_COMPLETE.
Report aggregate counts, output hash and permissions. Do not commit
the private output. Input digests are checked before/after, the
database is read-only and checkpointed, and publication is exclusive
with mode 0600. The CLI checks the pinned baseline counts rather
than quietly accepting a different corpus. First real run reported above.
Rights UNVERIFIED; no curriculum, learner state, scheduler, grading,
XP, eligibility or publication changes.
