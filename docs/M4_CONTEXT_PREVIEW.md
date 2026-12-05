# Private contextual lesson review preview

Tracking #164, parent #95. Follows merged #163, main
`d4d11f4ff851b5a9e90fe64758c3e3b0f4ae3dd4`. This opt-in offline review
interface uses the existing context demo CSS, navigation script and
pinned AdventureArt. It does not import content into practice.

Read the exact bank and follow-up review by SHA-256. Require matching
provisional status, snapshot and bank pin, exact coverage of unit
revision identities, consistent lesson and pair counts, source identity,
target and sentence spans, and matching morphology target. This checks
the retained sidecars, not the original database again; the bank was
validated separately. Trusted pinned inputs only. Only translation
proposals are accepted; the original gloss, sentences and translations
are not replaced. Pending review notes and proposed translations
are visible only after reveal. Duplicate sentence pairs are explicitly
marked and retain both unit identities. All private text is escaped.
No independent semantic approval or owner content acceptance is inferred
from merging code.

The previous assistant follow-up review inspected all ten stored
source anchors and proposed translation/teaching clarifications.
Nine distinct sentence pairs, two revisions sharing one pair.
The bank and notes are private, not committed. These are not new
source-derived sentences, grading rubrics or validated transfer probes.

```bash
uv run python -m english_exam.m4_context_preview \
  --bank /private/konkeroo_context_lesson_bank_private_v1.json \
  --bank-sha256 b7bcef69853e01bfcde4bcbb5d91d6afdc121d98de3993a9774f0e2a771b8e55 \
  --review /private/konkeroo_context_lesson_followup_review_private_v1.json \
  --review-sha256 e9db5ee0966a6986b3314f4598cf05f96298603087c3e90b7f467fb356b7944c \
  --output /private/konkeroo-context-review.html
```

Open the new private HTML in a JavaScript-enabled browser. Use a fresh
output path and private directory. Exclusive creation, mode 0600 on
POSIX; discard partial output after I/O errors. CSP pins the existing
script and permits embedded images/styles only; no network needed.
Responses are transient, cleared on navigation; no automatic grading,
learner state, XP, scheduler, schema or gate changes. Answers are in
the local page; this is not a secure assessment. Synthetic tests
check pending status, identity/coverage, spans, translation proposals,
escaping, duplicate warnings, pins and deterministic exclusive export.
Full locked CI required.

Next: owner review of actual sentence pairs, Persian translations,
word-part notes and navigation, then a separate explicit reviewed
revision and expanded lesson coverage. Affix/inference exercises,
priority shadow comparison, delayed transfer and private V2-to-V3
continuity smoke remain pending. #96 deferred, D-010 unchanged,
105 gates preserved; #95 and #97 open.


## Separate word-part retrieval (preview v2, #166)

After contextual meaning recall and reveal, lessons with an explicit
reviewed immediate affix step offer a separate base/affix recall stage
using the existing practice sentence. The proposed structure and affix
meaning are hidden until reveal; responses remain transient, ungraded,
and are cleared by the existing navigation. Unresolved lessons proceed
directly to the next lesson. Prefix and suffix are the only accepted
positions. No additional segmentation or source content is inferred.
For the pinned initial bank, seven lessons have an affix step and three
remain unresolved. This is same-context practice, not a novel-word or
delayed transfer assessment. Independent review, a separately authored
transfer sidecar and real learner adoption remain pending. Existing
private pins, eligibility, schema, scheduler and XP are unchanged.
Synthetic regression tests check stage routing, hidden feedback and
invalid positions. Full locked CI and actual private usability checks
are required; no local private-run claim for this change.


## Optional contextual inference (preview v3, #168)

A separate private JSON sidecar enables a new-word inference stage after
word-part retrieval. Supply both `--transfer PATH` and
`--transfer-sha256 DIGEST` in addition to the v2 inputs. Omit both to
retain the previous route. The sidecar schema:

- `version`: `context-transfer-probes-v1`; `status`: `ASSISTANT_PROVISIONAL`.
- `bank_sha256`, `snapshot_sha256`, `probe_count`, `probes`.
- Each probe: `artifact_sha256`, `unit_id`, `origin` (AUTHORED_PROVISIONAL),
  `studied_target`, `pattern_id`, `position`, `affix`, `target`,
  `base`, `sentence`, `sentence_span` (zero-based half-open),
  `meaning_fa`, `translation_fa`, `explanation_fa`.

Only exact affix-linked unit revisions and their taught pattern are
accepted. The initial validator permits simple lowercase alphabetic
prefix/base or base/suffix concatenation, distinct base and target,
one exact target span, and nonempty provisional feedback. Targets
must not recur in the bank targets or study/practice sentence tokens,
or in other probes' sentences. At most one probe per unit and unique
probe targets. This is a conservative exposure check, not a guarantee
of novelty: it does not inspect all feedback or the learner's history.
No automatic segmentation, meaning certification or prior-knowledge
inference is performed. Word spelling changes are intentionally deferred.
All feedback is escaped and reveal-gated; the same navigation clears
responses. No grading, persistence, mastery transfer, runtime scheduling,
XP, eligibility or schema changes. The optional sidecar contains private
authored content and must stay outside Git. Only synthetic examples
are included in regression tests. Authoring and independent semantic
review of actual probes and real private usability checks are pending.
No delayed retention or learning efficacy claims.
