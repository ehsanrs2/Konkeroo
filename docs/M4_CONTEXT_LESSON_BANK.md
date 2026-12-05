# Private provisional context lesson bank

Tracking #162, parent #95. Follows merged #161, main
`1df7cc90e0dc136585f796495c148d95d2ce88f1`. Owner requires meaningful sentence-first study
and explicit morphology where valid. This bank is private authored
content, not a new runtime or a verified grading rubric.

The initial review joins exact eligible surface-label unit revisions
and reviewed affix steps. A lesson contains the existing unit and
cluster identifiers, prompt digest, original concept gloss, proposed
POS, exact source question and stem/option reference, two different
authored sentences with Persian translations, and one optional
reviewed immediate affix step. Source occurrences are evidence of
the target's presence, not claims about correct answer positions.
No source excerpts are used as teaching sentences. No generated
sentence is represented as an original exam excerpt. Identical
target labels can have distinct unit revisions; preserve both.

The validator pins the content, unit profile, affix profile and
review bytes, checks their shared snapshot/lexical pins, reads
SQLite in memory with query-only, integrity and foreign-key checks,
compares the complete eligible prompt identity set, and checks
both eligibility flags for every selected unit, actual prompt hash,
original gloss and pinned cluster mapping. It verifies source-linked
target spans against confirmed-transcription stem or option text.
It checks exact unique target spans, distinct study/practice text,
nonempty Persian content, proposed POS and explicit reviewed affix
membership. Unresolved morphology stays null. This is structural
validation, not independent linguistic/semantic or pedagogical
validation. Trusted pinned inputs only. No scoring, answer leakage
certification, transfer task, learner writes, scheduler, XP, gates
or schema changes.

## Local private run

Both nested archive CRC checks, snapshot digest, SQLite integrity
and foreign keys succeeded. Inspected selected concept source
anchors and actual exam stems/options. Seven of the eleven
affix-linked exact-label units were selected; ambiguous and
unsuitable source-link examples deferred. Three further eligible
revisions have existing V3 rubric records. No rubric was changed
or applied to the new context tasks.

10 lessons, nine distinct targets, seven affix-linked lessons,
three unresolved. 20 sentence entries (18 distinct sentences:
one pair reused for two revisions of the same target).
All are assistant-provisional, requiring independent review before
actual study adoption. All 797 eligible revisions remain eligible,
105 gated units remain excluded, 787 eligible revisions do not yet
have a lesson in this bank. Two local runs using the same validation
logic produced byte-identical output. Private artifacts are outside Git.

| Private input/output | SHA-256 |
| --- | --- |
| Content | `5fc1d3b11135092bc82dec3a9ab0ee14ca048e1105ae6678d05ecad26421aa2a` |
| Unit profile | `f3bfc54682df5bfec29635a7555b48e3f4db320317fe62b0bdf8cb083dca42e7` |
| Affix profile | `21c9111a167a8000cdd6b3016fba2f96450888a084e530c98eaa86b9c4709a80` |
| konkeroo_context_lesson_review_private_v1.json | `5798d598c8fbbf496bb4eeac7c5690bb3b6649934f9d02645a1ce5c863b3ec56` |
| konkeroo_context_lesson_bank_private_v1.json | `b7bcef69853e01bfcde4bcbb5d91d6afdc121d98de3993a9774f0e2a771b8e55` |

Run `uv run python -m english_exam.m4_context_bank --help` for the
four input paths and SHA-256 pins; specify a fresh private --output.
Output sorted UTF-8 JSON, exclusive creation, mode 0600 on POSIX.
Use private parent permissions and discard incomplete output after
I/O errors. Do not commit the review or bank, original exam media
or learner data.

Next: independent content review and an opt-in read-only bank
lesson preview, explicit affix curriculum and distinct inference
tasks. Prioritize eligible unit coverage with quality review.
Separate context/affix evidence and delayed transfer from
existing bare recall. Priority shadow comparison and private
V2-to-V3 continuity smoke remain pending. #96 deferred, D-010
unchanged, #95 and #97 open.
