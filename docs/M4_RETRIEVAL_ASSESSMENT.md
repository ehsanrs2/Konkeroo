# M4 retrieval assessment foundation

Tracking: #99, parent #95, follows merged #98. Baseline main: 13382ae0f97d66717d2f8df000472cbbc1e903f5.

## Implemented scope

`english_exam.m4_assessment` is a standard-library-only, in-memory foundation for Pedagogy v2. It implements the exercise-format and answer-assessment subset of LEARNING_SCIENCE_AND_MOTIVATION.md. The existing terminal pilot, event database, content database, scheduler, and adaptive queue are unchanged.

`normalize_fa` (fa-v1) applies Unicode NFC, Arabic yeh/kaf to Persian equivalents, ZWNJ to a word boundary (space), whitespace collapse, and removal of terminal ASCII period/exclamation/question marks and Persian question marks. It preserves interior punctuation, negation, and word boundaries; it does not strip all spaces, perform stemming, infer synonyms, or fuzzy-match. Joined spellings, additional diacritics, other spelling changes, and alternative meanings are not automatically accepted. ZWNJ/space equivalence is a provisional matching policy for Persian meaning responses, not a universal spelling or tokenization rule; do not use it to assess spelling itself without a separate rubric. The function is intended for short text answers, not exact punctuation or grammar-form assessments.

An immutable AnswerRubric binds explicit accepted and explicitly incorrect aliases to an exact unit artifact digest and unit ID. Optional four-choice fallback requires four distinct normalized labels and IDs, exactly one correct choice matching an accepted alias, and explicitly incorrect distractors. Overlapping aliases, empty aliases, inconsistent choices and missing required identity fail closed. Comparison yields matched, known_incorrect, or unknown. Unknown does not mean incorrect; contradictory multi-answer input is not split into candidates or accepted on a partial match. Rubric SHA-256 covers exact alias strings/order, exact choice labels/IDs/order, unit revision and normalization version. A digest proves identity, not expert validation.

These classes validate structural consistency only. The caller must supply a semantically reviewed, eligible, sense/context-specific rubric; no rubric loader, proof of reviewer authority or DB eligibility adapter is implemented. No real corpus aliases were reviewed or published in this PR. No automatic changes to accepted answers from learner input.

## Stepwise practice

1. A RetrievalSession fixes an initial mental, typed or abstained attempt; typed input is classified without returning the result yet.
2. The caller can request authored choices only after that attempt. If choices are shown, an explicit selection or abstention must precede feedback.
3. Reveal returns accepted aliases and the separate initial match and choice outcomes.
4. A single explicit self-rating completes an immutable RetrievalEvidence value (retrieval-v1). It identifies the unit revision and rubric digest, mode, initial typed result if any, choice outcome and self-rating. An assisted correct choice cannot replace the original typed result. Mental attempts and abstentions never create an automatic typed match.

No raw learner response is stored in the session or evidence value. The calling UI must avoid logging it. The module is not a security or authentication boundary: the caller holds the rubric, and attempt acknowledgement is not proof of unaided recall. A matched result is a rubric match, not a validated retention measure. A correct assisted answer is recognition evidence only. Self-rating remains separate; no scheduler interval policy or mastery/award inference is applied.

## Validation

36 isolated synthetic pytest cases passed on Python 3.13.5 / pytest 9.0.2 (repository target is Python 3.12). Cases cover Persian half-space and whitespace, Arabic/Persian characters, terminal punctuation, explicit aliases, negation, mixed/contradictory responses, known incorrect versus unknown, empty responses, digest identity, conflicting/invalid rubrics, optional choices, invalid state transitions, separation of assisted and unaided evidence and raw response exclusion. Git blobs of both Python files exactly matched the tested local files. Whitespace checks for the two files passed. Ruff is unavailable locally; full repository CI, lint and format have not been verified. No actual learner or private corpus evaluation was run.

## Next and boundaries

Before integration, define the reviewed rubric provenance/eligibility adapter and versioned, atomic evidence persistence contract (event identity, hint exposure, assessment method, timestamp, rubric pin, legacy-event compatibility, and privacy). Keep historical self-ratings as legacy evidence; do not fabricate new assessment fields for them. Then prepare reviewed private variants and integrate optional typing and stepwise choices in a pilot, with self-assessment fallback for unknowns or unreviewed content. A standard exam-style MCQ pathway and delayed/held-out evaluation remain distinct work. Participation achievements can use existing event history under #97; retention/transfer awards remain locked until their evidence requirements are met. #96 remains deferred at owner request. No database changes, migrations, data upload, visibility changes, Android work or publication; D-010 remains unchanged.
