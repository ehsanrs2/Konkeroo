# Append-only context lesson expansion audit

Tracking #179, parent #95. Follows #178. Before accepting a new
private provisional bank revision, build it with the existing
`m4_context_bank` validator using an expanded review and new review
digest. Keep the prior review, bank and authoring packet intact.
Do not hand-edit a generated bank. The existing validator remains the
authority for content anchors, eligibility, POS, spans and morphology
structure; this audit complements it and does not repeat SQLite checks.

The audit reads three trusted digest-pinned JSON artifacts: previous
validated bank, authoring packet generated against that bank, and
expanded validated bank. It requires identical snapshot, unit profile,
affix profile and eligible totals, a new review revision, unchanged
complete previous lesson rows and at least one added lesson. Additions
must be drawn from the packet and preserve exact identity, cluster,
prompt digest, target, original gloss and source anchor. Partial
batches are valid; omitted candidates remain unadded, not failed
semantic reviews. All counts and distinct targets are checked. Neither
revision acquires independent semantic approval from this audit.
No learner data are opened.

## Local workflow

1. Run [context authoring](M4_CONTEXT_AUTHORING.md) on the current bank.
2. Author and independently review natural distinct sentence pairs,
   translations, sense/POS and valid morphology (or unresolved).
   Retain the complete previous review rows without edits, and append
   only reviewed candidates; defer unsuitable candidates.
3. Build the new bank with `m4_context_bank` and the same content,
   unit and affix inputs, supplying the new review path and digest.
4. Calculate and retain the new artifact digests. Audit the expansion:

```bash
uv run python -m english_exam.m4_context_expansion \
  --previous-bank /private/konkeroo_context_lesson_bank_private_v1.json \
  --previous-bank-sha256 <previous-bank-digest> \
  --packet /private/konkeroo_context_authoring_packet_v1.json \
  --packet-sha256 <packet-digest> \
  --expanded-bank /private/konkeroo_context_lesson_bank_private_v2.json \
  --expanded-bank-sha256 <expanded-bank-digest> \
  --output /private/konkeroo_context_expansion_audit_v2.json
```

Replace placeholders with verified full digests. Output contains
aggregate counts and artifact pins only, uses exclusive creation and
POSIX mode 0600. Keep private artifacts outside Git; use a private
parent directory. A successful audit is evidence of append-only
structural preservation, not proof of natural language quality,
retention, transfer, or readiness for runtime integration. Existing
transfer sidecars remain bound to their original bank digest and must
not be silently repinned. No ranking, scheduler, grading, XP, database,
eligibility or release changes. Synthetic tests only until actual
private execution and independent semantic review.
