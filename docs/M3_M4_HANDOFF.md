# M3 → M4 handoff (2026-11-25)

**Historical checkpoint:** For current runtime status and the next executable milestone, read [PEDAGOGY_V2_HANDOFF.md](PEDAGOGY_V2_HANDOFF.md). The acquisition evidence and publication gates below remain applicable.

Read ROADMAP.md, DECISIONS.md, Issue #57 and merged PR #58 (merge ed7b13bf011fe236315fba5d69ecd4e74752c885). This checkpoint supersedes older acquisition counts, not publication gates.

## State
Owner confirmed all 15 years 1391–1405, all Vocabulary/Cloze/Reading without corrections. 430 questions, 1720 options, 62 passages, 15 content attestations. 450 key positions retained; Q26–30 in 1402–1405 are math, excluded from English. 1391 A only; B/C/D excluded. Direct curation, no new OCR (D-014). 260 candidate joins, not final answer authority. 170 blocked: 1393 A key vs D paper (30); 1394 unknown key booklet (30); 1399 and 1401 missing numeric exam code (30 each); 1402 same (25); 1405 MasterTest unofficial unknown booklet (25). 1394 original JPG identity unresolved. 1404 source label flagged. Keep D-010/publication BLOCKED.

## Private artifact transfer
Owner must attach local archive `konkeroo_m3_handoff_private.zip` in new chat (not in public Git). SHA256 4898a771f472d93bb844e2bef9044edf502669104ba523fa17e312133eedb0e4. Contains confirmed SQLite, confirmed content/key JSON, confirmation manifests and review HTML. Original exam PDFs not bundled; request exact source only if needed.
Canonical DB: `konkeroo_1391_1405_learning_m3_batch4_confirmed.sqlite3`, SHA256 f85a91dad15c3e25d66fd814a3ee8a49cd9b0cecaece7b1e8460e6a508caff55. Integrity check ok and FK check empty rechecked at handoff. Full schema inspect via sqlite_master; tables exam_question, exam_option, exam_passage, exam_passage_emphasis, content_review_attestation, key_transcription, exam_alignment; guarded view exam_question_key_candidate. Do not infer data from hashes. No production integration yet.

## Next executable step M4.1
No M4 solutions produced yet. Verify archive and DB; make copy, inspect schema. Export key-free packet for 1391/510A Q1–30, including passages, options in original order and emphasis. Exclude answer values, hints and candidate joins. Solve from packet, record option or abstention, concise evidence and uncertainty; freeze digest before comparison. Do not claim experimental blinding if prior keys accessible. Separate ai_solution, source_key and reconciliation. Never overwrite source or attestations; blocked joins stay blocked. M4.2 compare only aligned candidates and adjudicate disagreements; M4.3 Persian explanations and distractor analysis; M4.4 vocabulary/grammar/skills; M4.5 learning units. Later adaptive recall, spaced repetition and Android. Pilot first, then batch. Use synthetic fixtures for public code/tests; no source text, answer values, personal data or DB in public Git until rights gate cleared. Check latest main/PRs, create scoped branch/PR, run tests or provide exact local commands; report blockers honestly.
