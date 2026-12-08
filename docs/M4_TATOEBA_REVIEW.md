# Private Tatoeba sentence review V1

Follows [Tatoeba candidate extraction](M4_TATOEBA_CANDIDATES.md),
tracking #187. This is a human-decision validator for the private
candidate packet. It does not create a context lesson or import content
into the supplemental sense catalog.

## Review contract

The review file is digest-bound to the exact candidate packet and has
one optional decision per candidate identity:

`(headword, English sentence ID, translation sentence ID)`.

The reviewer must explicitly select one of the candidate's
`candidate_sense_ids`; the extractor intentionally does not infer
which sense is expressed. Four independent checks are recorded:

- `semantic_review`: MATCHES_SENSE / MISMATCH / UNREVIEWED;
- `translation_review`: ACCURATE / INACCURATE / UNREVIEWED;
- `rights_review`: COMPATIBLE / INCOMPATIBLE / UNREVIEWED;
- `suitability_review`: SUITABLE / UNSUITABLE / UNREVIEWED.

A decision is one of ACCEPT, REJECT or HOLD. ACCEPT requires all four
positive findings. REJECT requires at least one explicit negative
finding. HOLD requires at least one pending check and no negative
finding. Every decision needs a reviewer note. Partial review is
allowed; all candidates without a decision remain explicitly unreviewed.

The validator rechecks sentence IDs, sentence URLs, exact headword
span, CC BY/CC0 license metadata, author attribution and the
CC-BY-original/CC0-translation incompatibility. It does not certify
that a source license claim is legally correct or that a human's
linguistic decision is accurate.

Only ACCEPT candidates are copied into the accepted sidecar, with the
chosen sense ID, original sentence pair, contributor names, sentence
URLs, both licenses and review note. Rejected and held items remain
as identity-level decisions, not copied sentence text. Source text is
never corrected in place. If a translation is inaccurate, reject it
and author a separate original Persian translation through the
authored-content workflow; do not silently modify the contributor's
sentence. No new learning unit or mastery identity is created.

## Review JSON example

```json
{
  "version": "tatoeba-sentence-review-v1",
  "status": "ASSISTANT_PROVISIONAL",
  "candidates_sha256": "<exact candidate packet digest>",
  "decisions": [
    {
      "headword": "rebuild",
      "english_sentence_id": 123,
      "translation_sentence_id": 456,
      "sense_id": "rebuild-verb",
      "decision": "ACCEPT",
      "semantic_review": "MATCHES_SENSE",
      "translation_review": "ACCURATE",
      "rights_review": "COMPATIBLE",
      "suitability_review": "SUITABLE",
      "review_note": "Sense, translation, context and source attribution checked."
    }
  ]
}
```

Omit decisions for candidates not yet reviewed. Do not mark a candidate
ACCEPT merely because the English word occurs in the sentence.

## Local use

```bash
root="$HOME/konkeroo-private"
uv run --dev python -m english_exam.m4_tatoeba_review \
  --candidates "$root/contextual/tatoeba-sentence-candidates.json" \
  --candidates-sha256 CANDIDATES_SHA256 \
  --review "$root/contextual/tatoeba-sentence-review.json" \
  --review-sha256 REVIEW_SHA256 \
  --output "$root/contextual/tatoeba-reviewed-candidates.json"
```

Use exact SHA-256 pins and a fresh private output path. Output is
deterministic and exclusive-created with POSIX mode 0600. It contains
full text and attribution for accepted pairs; keep it outside Git and
out of public logs.

Synthetic tests cover accepted/rejected/held and partial decisions,
sense selection, duplicate/unknown decision keys, span and license
tampering, digest binding, deterministic output and private file mode.
No real Tatoeba archives or 504 textbook sentences are included.
No runtime, scheduler, grading, learner DB, XP, schema or release
behavior changes. Independent bilingual and rights review remain
owner responsibilities.
