# Roadmap — dependency-driven, reviewable milestones

This is a *direction and execution order*, not a delivery-date commitment. Mark an item done only when its code, tests, review, and artifacts have been checked. For current code, GitHub `main` is the baseline; test-pass claims require test evidence.

| ID | Workstream | Status as of 2026-11-25 | Exit gate |
| --- | --- | --- | --- |
| M0 | Repo/bootstrap, safety rules, source preservation | **Implemented** | Versioned project and documented invariants |
| M1 | 1396 English paper import | **Implemented on main** | 30 validated questions; page provenance and non-text manifest |
| M2a | Answer-key foundation + 1395 native paired-grid import | **Importer on main; direct Q1–30 reading owner-confirmed (2026-11-25)** | Keep full staged key and match exam booklet/English section |
| M2b | 1396 direct-visual English key curation | **Existing curated key matches all 30 new owner-confirmed positions (2026-11-25); historical ledger unchanged** | Retain exact review evidence and initial-key authority |
| M2c | Provisional 1396 key-to-exam alignment | **Source-present original exam+key integration owner-reported PASS; PR #38 merged** | 30 initial-key structural joins with pinned revision, no answer promotion |
| M2d | Other native paired grids (1401, 1402, 1404) | **Generic family-wide strict table probe in PR #42; variant/edition attribution and real-media acceptance pending** | Reuse 1395 validated importer, safely inspect three other native grids together, retain exceptions |
| M2e | Broken-font paired grids (1397–1399) | **Family-wide Q1-anchored glyph candidate probe in PR #44; source-page reconciliation pending** | Repo-LFS pinned sources, collision/ambiguity rejection, no unverified final key |
| M2f | Rendered paired keys (1392–1394; includes JPG) | **3/3 original LFS objects confirmed locally (2026-11-25), but 0/4 pages yielded ruled-region/cell candidates; source-bound morphology profiling in progress** | Real-page layout diagnosis, visual cell mapping, edition attribution and evidence flags; no official-key pass |
| M2g | 1391 four-booklet legacy grid | **Not started** | Variant-safe cross-page join; multiple accepted positions |
| M2h | Personalized report keys (1403 native, 1400 raster) | **Not started** | Key vs candidate columns separated; deletion/positive-effect preserved |
| M2i | Corpus completeness + 1405 no-key status | **Not started** | Explicit coverage/unsupported/absent matrix |
| M3 | Exam-paper English-section import across remaining years | **Batch triage started; full multi-year import not implemented** | Shared processing per source family with per-item exception log, not annual human signoff |
| M4 | Provisional assistant corrections, optional independent review and release gate | **In progress; owner opted out of routine per-item human checks (2026-11-11)** | Source-anchored provisional text, explicit uncertainty, separate release gate |
| M4a | 1396 Vocabulary Q1–10 source-backed editorial proposals | **11 human ACCEPTED decisions recorded (PR #19)** | Owner-reported findings; raw stage unmodified, no final dataset promotion |
| M4b | 1396 Cloze passage and Q11–15 source editorial review | **Merged on main; independent approval pending** | Seven short correction proposals and one unresolved text-order defect |
| M4c | 1396 Reading passages 1–3 and Q16–30 assistant-source provisional review | **Three in-memory previews merged (PR #31/#33/#36); owner-reported real-PDF Passage 2/3 tests passed** | 36 short proposals, 5 anomaly diagnostics, 4 printed oddities; no independent-human attestations or release |
| M4d | 1396 independent-review docket and educational release gate | **Merged; 19 reviewed, 75 pending; release blocked** | 94 source-linked tasks and evidence-bearing decisions |
| M4e | Bind human review evidence to exact artifact revisions | **Merged in PR #17** | Git blob revision pins, stale-approval rejection, Vocabulary handoff |
| M4f | Independent Cloze human review (1396 Q11–15) | **8/8 Cloze decisions recorded; PR #27 merged** | 7 edits + 1 token-order anomaly, original PDF pages 2–3 |
| M5 | Independent AI answering, explanations, and conflict review | **Not started** | Separate official/AI/final; provenance and error analysis |
| M6 | Vocabulary/skill enrichment, cloze/reading practice model | **Not started** | Context-aware word frequency/importance and reviewed skill tags |
| M7 | Android MVP with offline verified dataset | **Not started** | Functional retrieval practice, accessibility, safe local persistence |
| M8 | Adaptive scheduling, analytics and motivation | **Not started** | Retention, calibration, interleaving, meaningful streaks and goals |
| M9 | Learning-outcome evaluation and publication readiness | **Not started** | Held-out evaluation, privacy/copyright review and documented limitations |

Dependencies may be interleaved: additional exam parsers (M3) are needed before matching keys of those years to English sections. M2b does not require solving all other years first. M4–M9 are product targets, not claims about present functionality.

## Tatoeba provisional lesson evidence gate

#210 real 504 audit passed: 141 exact observed headwords, one further
attested base candidate, 39 regular hypotheses, 323 without links.
See [504 expanded coverage](M4_504_EXPANDED_COVERAGE.md).
Next: [Tatoeba lesson evidence](M4_TATOEBA_LESSON_EVIDENCE.md)
for the pinned 62 drafts / 57 distinct spellings, using the existing
source-pair scanner and four locally captured archives. Separate
research-only lesson IDs and null selections, no synthetic catalog
or rights status promotion. Real run and bilingual review pending.

## Expanded 504 descriptive overlap

[Expanded 504 coverage audit](M4_504_EXPANDED_COVERAGE.md) compares
the pinned headword layer with exact exam surfaces, exact-spelling
OEWN form links, regular hypotheses, Nonkid, installed R1 targets
and provisional affix ledger targets. Separate headword and exam
surface partitions; no reallocation of counts or semantic approval.
Real private execution pending; no source content or curriculum
publication.

## Affix ledger validation

The five private R1 artifacts were checked with an equivalent local
validator: all 195 identities and 62 draft lessons preserved; zero
accepted Senses. The repository validator adds fail-closed digest,
review/context/projection and lesson/transfer checks. This is a
structural gate only; unlike retains a separate grammar route.
Next: descriptive 504 overlap, not content approval. See
[M4 context routing](M4_OEWN_CONTEXT_ROUTING.md).

## Full affix review ledger checkpoint (2026-12-14)

#207 real export passed; all 195 proposal identities (194 forms) now
have provisional review records. Independently checked all 562
remaining contexts and source counts against the pinned exam snapshot.
The combined private ledger contains 62 authored bilingual lesson
drafts and 25 transfer exercises; 13 lessons have no proposed OEWN ID.
See [context routing](M4_OEWN_CONTEXT_ROUTING.md) for hashes, structural
checks, five restricted analyses and nineteen remaining Sense/edge
gaps. Next: review-contract validation and separate 504 overlap and
contextual sentence evidence. No automatic profile expansion, semantic
approval, learner-state or runtime changes.

## Affix diagnostic review and full remaining export (2026-12-14)

#206 private run passed: 195 hypotheses across 194 forms. Uploaded
13 diagnostic packets reviewed provisionally, 77 source contexts
verified against the pinned exam snapshot, 15 bilingual lesson
drafts. The Sense-edge and contextual meaning decisions remain
independent. See [context routing](M4_OEWN_CONTEXT_ROUTING.md) for
artifact pins and limitations. Export all 182 remaining hypotheses
in one run, with bounded logical batches, before further review.
No approved profile expansion, catalog or runtime changes.

## Contextual routing and affix candidate expansion

[M4 contextual routing](M4_OEWN_CONTEXT_ROUTING.md) separates
nonexclusive review routes and collision flags from verified meaning.
The pinned 4,708-row derivation sidecar remains the source of all
original evidence. New exact-form affix candidates use restricted
POS-pair hypotheses, one-hop Sense edges, and separately marked
prefix spelling/POS evidence. The 17-pattern/70-form profile remains
unchanged; -ize is proposal-only. Next gate: real private execution
and contextual review of bounded packets with original case and
OEWN definitions. No curriculum or runtime changes.

## Derivation sample review checkpoint (2026-12-13)

#204 real run passed. 18,484 directed derivation edges; 2,185 surface
types with edges; 61 of 70 prior affix members have some edge evidence.
The 36-row sample was reviewed provisionally in chat; all 5,586
occurrences and role/year distributions reproduced from the pinned exam
snapshot. Forty candidate entries, eight authored affix lesson drafts
(six existing members, two new proposals). See
[M4 derivation evidence](M4_OEWN_DERIVATION.md) for private pins and
limitations. Next: contextual routing and bounded affix candidate
expansion; preserve grammar/logic, homographs, source evidence and all
counts. No automatic segmentation or semantic/ranking approval.

## Derivation and affix evidence gate (2026-12-13)

The #203 private full-corpus run reported success: 2,108 direct Nonkid
surface matches, 62 additional source-form candidates, 731 additional
regular hypotheses, 1,393 other OEWN candidate rows and 414 rows
without candidates (6,495 occurrences). See
[M4 exam surface coverage](M4_OEWN_EXAM_SURFACE.md) for the output pin.
Next: [one-hop derivation and affix evidence](M4_OEWN_DERIVATION.md),
preserving all source directions, excluding hypothesis-only seeds,
joining only the 70 exact existing affix profile members, and sampling
all five coverage groups plus prefix/suffix examples. No automatic
segmentation, lemma or Sense merges, curriculum or runtime changes.

## Exam surface coverage expansion (2026-12-13)

The owner-reported #202 run passed. Uploaded candidate/packet artifacts
were compared in chat: 59 matching contexts, two reverse-form rows,
one overlapping regular hypothesis, 12 phrase hits representing 10
occurrences of six expressions. Private provisional review delta
recorded in [M4 OEWN exam surface coverage](M4_OEWN_EXAM_SURFACE.md).
Next gate: descriptive full 4,708-surface-type candidate inventory,
including all 2,600 unmatched Nonkid types. No automatic lemma/Sense
merges, ranking, curriculum or runtime changes.

## Contextual form and phrase review gate (2026-12-12)

First 12 packets exported and reviewed provisionally; the direct lookup
missed verbal readings for inflected surface spellings. See #187 for
private artifact pins and owner-reported counts. The new
[M4 contextual form lookup](M4_OEWN_CONTEXT_FORMS.md) separates exact
headwords, upstream lexical forms, dictionary-checked regular hypotheses
and sampled multiword/template spans. It does not choose Senses. The
initial 12-packet/59-context run and manual candidate review are required
before corpus-wide expansion. No runtime or publication change.

## External lexical source acquisition checkpoint (2026-12-09)

Owner-reported local acquisition/audit is complete for the pinned OEWN 2025
archive (SHA-256 `7d749f6e2c39e6970e4997839dcf6e42fd281f3c2fae0171d2192bae8cfa4b51`):
73 JSON members, 128,009 lemmas, 135,969 lexical entries, 185,129 Senses and
107,519 Synsets; structural relation, reference and POS checks reported no
mismatches. Nonkid's 5,000-word CSV snapshot is also locally pinned
(1,380,019 bytes; SHA-256
`a53e1d2c9bfdc852730681e574ec163462d5c1ff5a63d89a76ee70ec1f1309fa`) and
audited for unique words, continuous ranks and complete fields.

The merged [OEWN importer PR #196](https://github.com/ehsanrs2/Konkeroo/pull/196)
adds a private SQLite lexical sidecar importer, source/POS/sense identity
preservation and 11 synthetic tests. GitHub CI passes on Python 3.12
(913 passed, 38 source-dependent skipped; Ruff lint, format and whitespace
checks pass). Owner-reported real import completed on 2026-12-12, with
252,227,584-byte SQLite sidecar (0600), exact expected counts and both
license notices retained. [Import checkpoint](M4_OEWN_IMPORT.md) records
all pins. Independent OEWN audit reported complete on 2026-12-12, including
113,629 Sense edges and 131,098 Synset edges. Rights review remains
pending. Nonkid private import (#198) reported complete on 2026-12-12:
5,000 rows, 2,156,671-byte JSON (0600), SHA-256
`cc4e563b590d6c2faaf5e6f70299f32e6fa8b63eee143197faf69b8a3b2a9de3`.
Independent CSV audit and OEWN headword/POS crosswalk reported complete
on 2026-12-12: 4,950 headword matches, 4,900 POS-compatible rows,
24,644 candidate Senses and 3,955 multi-candidate rows. No semantic
approval. Private exam evidence R1 reported complete on 2026-12-12:
2,108 of 4,708 exam surface types match Nonkid; 2,600 remain outside it.
146 rows meet the first provisional review policy and 12 were selected.
The 1,848 observed unclassified rows remain eligible for later analysis;
no automatic ranking or curriculum exclusion. Next: inspect the actual
12 packets and conduct provisional Sense/context review. See [Nonkid import](M4_NONKID_IMPORT.md). No source data is committed
and no learner/runtime behavior changes.

## Active learning-knowledge sequence — M3/M4 checkpoint (2026-11-28)

The latest [M3/M4 handoff](M3_M4_HANDOFF.md) supersedes the older acquisition status and milestone numbering below. The historical M4a–M4f editorial tasks and M5–M9 product targets are retained for traceability, not treated as prerequisites to this pilot.

| ID | Status | Exit gate |
| --- | --- | --- |
| M3 | Content owner-confirmed locally: 430 questions, 1720 options, 62 passages, 15 attestations | Key alignment exceptions remain separate (260 candidates, 170 blocked); public release blocked |
| M4.1 | All 430 questions have local frozen first-pass hypotheses across 1391–1405 (409 selected, 21 abstentions) | Reproducible key-excluded packets, frozen independent-pass hypotheses |
| M4.2 | 430 local reconciliation records: 251 agreements, 2 disagreements, 7 aligned abstentions, 170 alignment-blocked; two separate provisional conflict reviews | Retain uncertainty, key provenance and conflicts; no automatic final answer |
| M4.3 | Private 1391–1405: all 430 questions have provisional Persian explanations; all four options analyzed for every 1393–1405 question, including abstentions and the two 1400 conflicts | Preserve evidence and caveats; no verified release |
| M4.4 | Private 1391–1405: 902 revision-scoped provisional concept records, 914 question links, all 430 questions covered | Source-linked, deduplicated educational concepts |
| M4.5 | Private 1391–1405: 902 learning units and feedback records; 797 private-practice eligible, 105 review-required; no learner release | Separate prompts and feedback, revision gates and self-assessment; no release or mastery claim |

Batch expansion (#67, #69, #71, #73, #75, #77, #79, #81): all 430 questions now have frozen first-pass records and provisional educational coverage (1391–1405). This is coverage completion, not final semantic approval. 170 key alignments remain blocked and two 1400 conflicts have separate unresolved provisional reviews. Quality records total one owner-confirmed printed defect, 59 suspected observations, and one packet limitation. See [all-question first-pass checkpoint](M4_ALL_SOLVED_1394_LEARNING.md), [1400–1401 learning checkpoint](M4_LEARNING_1400_1401.md) and [full educational coverage checkpoint](M4_LEARNING_COMPLETE.md). The initial [corpus audit and exact grouping checkpoint](M4_CORPUS_AUDIT.md) (#83) structurally checks all 430 explanations, 902 units and 914 anchors; 19 exact label/gloss groups map 902 original concept records to 878 provisional clusters, with 22 same-label groups requiring sense review. All 105 review-required units remain gated. The [sense review and learner-event contract](M4_SENSE_REVIEW_AND_LEARNER_EVENTS.md) (#85) reviews the 22 pending groups: 14 grouped and eight kept separate, yielding 862 provisional clusters. No review gate was cleared. The [learner event store implementation](M4_LEARNER_EVENT_STORE.md) (#87) adds revision-pinned SQLite persistence and replay, with 15 isolated synthetic tests and a private 797-unit lifecycle smoke test; all 105 gated units were rejected. The [pilot scheduler and review queue](M4_SPACED_REPETITION.md) (#89) implement versioned per-unit intervals, replay-derived due state and stable eligible due/new queues; 36 isolated tests and a private 797-unit scheduling smoke test passed, with 105 gated units excluded. The [adaptive queue and progress projection](M4_ADAPTIVE_QUEUE.md) (#91) add revision-pinned concept metadata, due-backlog priority, bounded new-unit ranking, duplicate-prompt deferral and self-assessment summaries; 17 new and 36 prior scheduler tests passed locally, plus the private 797-unit smoke test. The [interactive local practice pilot](M4_INTERACTIVE_PILOT.md) (#93) connects the existing engine to a bounded terminal session with explicit retrieval and rating, due times, restart from committed events, and progress summaries; eight new and 53 prior scheduler/adaptive tests passed locally, plus a private three-process CLI smoke test. Owner feedback initiated [evidence-informed learning design and motivation research](LEARNING_SCIENCE_AND_MOTIVATION.md) (#95, #97). The [V2 retrieval assessment foundation](M4_RETRIEVAL_ASSESSMENT.md) (#99) implements conservative Persian normalization, explicitly authored rubric matching, and transient stepwise retrieval evidence; 36 isolated synthetic tests passed locally. The [private meaning-rubric catalog](M4_RUBRIC_CATALOG.md) (#101) implements a pinned, read-only catalog loader, with 24 assistant-provisional rubrics for 12 labels kept privately; 14 new and 36 prior isolated tests passed. The [atomic learning evidence store](M4_LEARNING_EVIDENCE.md) (#103) implements opt-in learner schema v2, preserving the original event stream and recording provisional retrieval evidence atomically; 10 new and 50 prior isolated tests passed, with a disposable private-catalog smoke test. The [Pedagogy v2 handoff](PEDAGOGY_V2_HANDOFF.md) records the merged #104 checkpoint and verified CI, private transfer pins, and continuation contract. The [Interactive Pilot v2](M4_INTERACTIVE_PILOT_V2.md) (#105) connects the pinned catalog and atomic evidence store to a separate opt-in terminal entry point; synthetic and private smoke tests are recorded in its contract. The [append-only meaning-rubric expansion](M4_RUBRIC_EXPANSION.md) (#108) privately increases coverage from 24 to 55 exact eligible meaning-recall units and validates preservation of the previous catalog revision and evidence. The [participation achievement engine](M4_PARTICIPATION_ACHIEVEMENTS.md) (#110, parent #97) projects five versioned participation awards and optional weekly day goals from pinned committed history; three learning-evidence rules remain locked. The [Adventure visual identity and offline gallery](M4_ADVENTURE_GALLERY.md) (#112, parent #97) implements original medallions and a local bilingual report from real participation state, anchored to the owner-selected fantasy concept. The [bounded daily quest engine](M4_QUESTS.md) (#114, parent #97) adds optional fixed daily review/exploration plans and reuses weekly progress; the owner accepts Adventure as the MVP visual identity. The [retained daily quest integration](M4_QUEST_INTEGRATION.md) (#116, parent #97) adds optional private plan files, V2 terminal summaries and the bilingual Adventure quest panel. The [personal review best](M4_PERSONAL_BEST.md) (#118, parent #97) compares closed daily review plans with matching limits and targets, and adds an optional bilingual Adventure panel. The [Adventure XP/level candidate and usability protocol](M4_XP_PREVIEW.md) (#120, parent #97) adds a synthetic-only paired preview with finite milestone progression, not live rewards. The [owner-approved asset library](ADVENTURE_ASSETS.md) (#122) and [PNG UI integration](M4_ADVENTURE_PNG_UI.md) (#124) replace the gallery and synthetic preview artwork with verified owner-supplied PNGs and retain English as the default. The [disposable MVP usability workspace](M4_MVP_USABILITY.md) (#126) provides a small original synthetic practice workspace, actual V2/quest/gallery workflows and paired fictional XP previews. The owner reports successful MVP functional testing and selects optional, disableable XP and Level. The [optional demo progression pilot](M4_OPTIONAL_PROGRESSION.md) (#128) calculates a finite display from actual demo participation awards, default off. The [local demo preferences](M4_DEMO_PREFERENCES.md) (#130) remember the optional display choice in an independent sidecar, with default off and per-export overrides. The [private learner progression stage](M4_PRIVATE_PROGRESSION.md) (#132) records all five positive owner acceptance checks and supports explicit default-off cosmetic XP in ordinary private exports, without persistent reward balances. The [V3 private rubric expansion](M4_RUBRIC_EXPANSION_V3.md) (#134) adds 34 exact eligible meaning-recall records (89 total), with a reusable pinned append-only audit. The [disposable revision continuity smoke](M4_REVISION_SMOKE.md) (#136) exercises pinned catalog switching, actual V2 practice and unchanged historical projections using a fresh temporary learner store. The [corpus-driven vocabulary research and design proposal](M4_VOCABULARY_SELECTION_RESEARCH.md) (#138) records frequency/range/dispersion, role-aware selection, thematic/contextual learning and a staged local profile/evaluation plan. The [private exam surface-token profile](M4_CORPUS_SURFACE_PROFILE.md) (#140) counts source stems, options and passages by role/year, with 24,724 occurrences and 4,708 surface types in the pinned private corpus. The [private lexical candidate profile](M4_LEXICAL_CANDIDATES.md) (#142) annotates all 4,708 forms with conservative function/logical/ambiguous hints and 489 exact eligible vocabulary cluster label links, retaining unclassified forms. The [reviewed noun inflection candidate profile](M4_LEXICAL_IDENTITY.md) (#144) records 16 provisional pairs covering 32 surface forms and 895 occurrences without merging identities or transferring mastery. The [verb and derivational family candidate profile](M4_WORD_FAMILIES.md) (#146) covers 18 reviewed candidate families, separating regular/irregular forms from derivational lexemes and preserving their identities. The [contiguous phrase candidate profile](M4_PHRASE_CANDIDATES.md) (#148) extracts repeated two- to four-token windows, with 3,984 private candidates and a 24-phrase provisional contextual review. The [passage-supported thematic candidate network](M4_THEMATIC_NETWORK.md) (#150) records five provisional themes, 23 Reading passages, 40 distinct expressions and 149 within-theme co-occurrence edges. The [chronological surface priority benchmark](M4_PRIORITY_BENCHMARK.md) (#152) compares six development-only policies at four equal budgets on 1402–1403 and 1404–1405, with exact surface token/type coverage and development ceilings. Year range and dispersion are promising for overall coverage, not established learning benefits. The [unit-level lexical feature candidates](M4_UNIT_LEXICAL_PROFILE.md) (#154) attach exact-label provisional surface features to 513 of 797 eligible revisions, retaining explicit missing-feature reasons for all others. Owner requires [context-first study and explicit morphology](M4_CONTEXT_MORPHOLOGY.md) (#156, 2026-12-03): meaningful reviewed sentences, valid prefixes/roots/suffixes, separate retrieval and transfer evidence. The [synthetic context and morphology demo](M4_CONTEXT_DEMO.md) (#158) implements five original offline sentence-first lessons with explicit word parts, separate recall/inference and no learner writes. Owner confirmed successful local demo execution on 2026-12-05 (functional smoke, not full usability or efficacy). The [reviewed affix candidates](M4_AFFIX_CANDIDATES.md) (#160) cover 17 provisional derivational patterns and 78 observed forms with explicit bases and written-base changes. The [private provisional context lesson bank](M4_CONTEXT_LESSON_BANK.md) (#162) covers ten exact eligible revisions with authored sentence pairs and seven affix links, preserving source evidence and all eligibility gates. The [private contextual review preview](M4_CONTEXT_PREVIEW.md) (#164) exposes the ten provisional sentence pairs with original and proposed translations separately, marks duplicated pairs, and does not change practice. Next: owner lesson review, expanded reviewed bank and explicit affix/inference practice, alongside shadow comparison of bounded new-item candidates against adaptive-v1 on identical current learner-state inputs, retaining due-first and fallback; no runtime adoption before reviewed lesson readiness; review contextual POS/sense and unmapped important terms separately. Do not use the all-year mapping as development-only evidence or tune against the retrospective test and treat it as unseen; run the private V2-to-V3 smoke and continue conservative rubric/feedback review separately. Evaluate learning and engagement independently. Android remains downstream of pilot evaluation and release gates. Database versioning (#96) is explicitly deferred by the owner; no database changes. Android and publication remain downstream of the data and release gates.

See [M4.5 learning units](M4_5_LEARNING_UNITS.md). See [M4 pilot protocol](M4_PILOT_PROTOCOL.md) and [Issue #59](https://github.com/ehsanrs2/Konkeroo/issues/59). Public release remains blocked by D-010. No final verified answers or production database integration are claimed. Acquisition details below are historical.

The contextual preview v2 (#166) adds separate reveal-gated word-part recall for explicit affix-linked lessons; novel-word inference remains a separately reviewed follow-up. See [context preview](M4_CONTEXT_PREVIEW.md). No runtime adoption or gate changes.

The optional contextual inference preview v3 (#168) adds a digest-pinned private probe sidecar, exact taught-affix validation and reveal-gated contextual inference; actual probe authoring and independent semantic review remain pending. See [context preview](M4_CONTEXT_PREVIEW.md). No runtime adoption or gate changes.

The [private affix curriculum authoring inventory](M4_AFFIX_CURRICULUM_INVENTORY.md) (#170) links exact lesson affix steps to the pinned profile, exposes missing coverage and orders candidate patterns by selected corpus support. Real private execution and transfer authoring remain pending; not a runtime teaching rank.

The [lexical priority shadow comparison](M4_PRIORITY_SHADOW.md) (#172) compares adaptive-v1 with bounded mapped-slot year-range/frequency ordering on one captured history. The private scripted evaluation and expanded V2 research are owner-reported complete; context readiness remains pending. No runtime adoption.

The [V2 lexical priority research decision](M4_LEXICAL_PRIORITY_V2_DECISION.md) (#175) retains adaptive-v1 after the reported 48-case reproduction and 2,458,080-row synthetic study. Keep experimental variants shadow-only; prioritize contextual lesson readiness, missing-feature access and separate delayed recall/transfer evaluation. No educational efficacy claim or source/gate changes.

The [context lesson expansion authoring packet](M4_CONTEXT_AUTHORING.md) (#177) prepares bounded private source-anchored candidates, excludes prior lesson identities and separates missing-feature reasons. Actual private packet, authored lessons and independent review remain pending; no runtime adoption.

The [append-only context lesson expansion audit](M4_CONTEXT_EXPANSION.md) (#179) checks exact preservation of previous validated rows and packet-bound additions under unchanged content/profile pins. Real authoring, private execution and independent review remain pending; no runtime adoption.

The [private artifact layout](PRIVATE_ARTIFACT_LAYOUT.md) (#181) provides local copy-only organization, known pin checks, missing/conflict inventory and an optional verified registered-artifact backup. Historical flat paths and V2 research remain untouched. Local execution and missing contextual/affix authoring recovery remain pending; #96 deferred.

The [contextual curriculum rebuild R1](M4_CONTEXT_REBUILD_R1.md) (#183) delivers a fresh private provisional bank (40 lessons, 25 morphology steps, 14 transfer probes) and 17 affix patterns after partial historical artifact recovery. New pins are separate; historical missing files remain missing. Owner reports exact installed-validator byte comparison and successful local installation (2026-12-06); independent semantic review remains pending. No runtime adoption.

The [contextual curriculum expansion R2](M4_CONTEXT_EXPANSION_R2.md) (#185) delivers 20 additional provisional lessons (60 total), preserves all R1 rows, retains the affix profile and revalidates the 14 prior transfer probes plus one new probe. Owner-local R2 installed-validator comparison and independent semantic review pending; no runtime adoption.

The [supplemental 504 vocabulary source review](M4_SUPPLEMENTAL_504_VOCABULARY.md) (#187) reports 141 exact observed headwords of 504, 41 eligible label matches and six R1 targets from a private descriptive comparison. Source rights and contextual review remain prerequisites; separate supplemental catalog and offline overlap importer proposed. No runtime or ranking change.

The [offline supplemental overlap audit](M4_SUPPLEMENTAL_OVERLAP.md) (#187) recomputes pinned lexical profiles, counts exact observed and eligible external headwords, flags multiple-cluster labels, and reports existing bank overlap without importing content. Real 504 reproduction and rights/semantic review remain pending. No runtime or ranking change.

The [private supplemental sense catalog](M4_SUPPLEMENTAL_CATALOG.md) (#187) validates authored bilingual sentence pairs, multiple source memberships, distinct proposed senses and optional exact-bank-row crosswalks. Local rights declarations and independent semantic review are separate; no imported 504 data or runtime adoption.


The [supplemental morphology sidecar](M4_SUPPLEMENTAL_MORPHOLOGY.md) (#187) attaches exact reviewed affix-profile members to every supplemental sense, with explicit base/derived POS, base meaning, spans and unresolved reasons. It does not infer from substrings or create learning units. Real source authoring and independent morphological review remain pending.


The [offline Tatoeba sentence candidate extractor](M4_TATOEBA_CANDIDATES.md) (#187) parses pinned detailed-sentence, link, base-lineage and CC0 exports; preserves per-sentence authors, URLs and licenses; and emits bounded English/Persian pairs for human sense review. No textbook sentences, actual Tatoeba data or learning units are committed. Local export execution and bilingual review remain pending.


The [Tatoeba candidate review sidecar](M4_TATOEBA_REVIEW.md) (#187) records separate human sense, translation, rights and suitability decisions against exact candidate-packet pins. ACCEPT requires all positive checks; partial review preserves unreviewed candidates. Accepted pairs retain per-sentence attribution and licenses; no learning units or runtime adoption.


The [pinned Openjam 504 importer](M4_OPENJAM_504_CANDIDATES.md) (#187) creates private headword and sense/example candidates from 504 words and 1,046 senses. Its source status stays UNVERIFIED because the underlying word-list provenance and upstream Persian-translation review claims need owner resolution. Exact textbook example sentences are not imported. Descriptive corpus overlap and independent content review precede any curriculum adapter.

The [external lexical source review](M4_EXTERNAL_LEXICAL_SOURCES.md) (#187) records a digest-pinned Open English WordNet 2025 core release and the public Nonkid 5,000-word dataset declaration. Nonkid's AI-assisted definitions are grounded on OEWN, and its rank ordering traces to wordfreq; the CSV snapshot digest and local archive validation are now recorded above; upstream rank licensing review remains pending. The OEWN sidecar is private and no runtime behavior is changed.

## Historical direct-curation sequence (owner decision 2026-11-25)

1. Obtain remaining original keys and exam papers by upload, directly read their source claims and preserve unknown/ambiguous entries. Do not expand OCR or geometry tooling merely to acquire this finite corpus.
2. Review answer positions in compact batches, record explicit owner confirmation bound to the exact artifact digest, and preserve local JSON/SQLite staging. Only metadata manifests enter public GitHub pending D-010.
3. Match source booklet/edition and printed question numbers against actual exam questions before attaching answers; do not infer English ranges. Keep independent AI solutions and final answer authority distinct.
4. Proceed toward the core learning application as the curated corpus becomes usable. Existing family probes are optional diagnostics, not the critical path. See D-014 and [Issue #57](https://github.com/ehsanrs2/Konkeroo/issues/57).

The 1392–1394 batch records confirmed readings, not aligned or final verified keys. Original PDFs for 1392 and 1393 match repository LFS pins; the 1394 upload is a WebP derivative with unknown booklet/edition and unverified repository identity. The old ruled-grid detector found zero candidates on four actual pages, so the optional profiler PR #56 is not a dependency.

The second owner-confirmed batch (1395–1399) adds 150 printed positions with zero corrections. All five PDFs match repository SHA pins; 1399 exam code is unprinted and the single uploaded page has a 1/2 footer, but Q1–30 are present. Cumulative local staging: 240 positions, eight years, two review batches. See [second manifest](../dataset/staged/1395-1399-direct-key-review.manifest.json). The third batch adds 210 selected positions from 1391 A and 1400–1405. B/C/D (90 positions) are excluded by owner. All 15 years now have confirmed readings (450 active positions; three review batches). 1405 is a third-party MasterTest image, not an official repository key. The 1391 exam 510A (code 1277) matches booklet A and English Q1–30 (PDF pp. 2–7); other new alignments remain pending. See [third manifest](../dataset/staged/1391-1400-1405-direct-key-review.manifest.json). Next: direct exam content curation, beginning with 1391 A. New exam alignment and final verification remain separate.

## Historical sequence — batch-first (owner decision 2026-11-14; superseded for acquisition priority)

1. **Start with a single corpus-wide inventory.** Use `uv run --dev python -m english_exam.batch_inventory --source-dir source` and keep its `SOURCES_INCOMPLETE` / pointer / missing / mismatch statuses explicit. This operation is read-only; it is **not** full-year import or semantic answer checking.
2. **Implement representative technical source families in batches.** First, [native paired family probe](NATIVE_PAIRED_FAMILY.md) (PR #42) reuses the 1395 validated importer and scans 1401/02/04 in a single run, without inventing variant/edition attribution. Then use the [broken-font glyph family probe](BROKEN_FONT_FAMILY.md) (PR #44) for 1397–99 (unique source glyphs only, multi-page still partial), followed by 1392–94 rendered-media triage (not visual key decoding), 1391 legacy, and 1400/1403 personalized families. Source-specific question ranges, booklets, editions and candidate/official columns remain required; do not build an unsafe one-size-fits-all key importer.
3. **Let assistant-led provisional quality checks carry development forward** without annual owner signoff queues. Record source hashes, structure checks, method attribution and localized exception classifications. Keep question text and answers private/local; publish at most non-content manifests until rights and answer authority are settled.
4. **Advance app-learning architecture and independent AI solving after source-family coverage**, while maintaining separate `INITIAL` source claims, optional audit and `final_verified` authority. The 1396 initial-key test passed locally after PR #38. Source redistribution decision D-010 and final release remain explicitly open, and cannot be cleared by model confidence alone.

Batch workflow details: [BATCH_FIRST_MULTYEAR.md](BATCH_FIRST_MULTYEAR.md), tracking [Issue #39](https://github.com/ehsanrs2/Konkeroo/issues/39). No further requirement to request the owner's approval for each year merely to proceed with *provisional* extraction or corrections.

## Definition of Done for every parser milestone

- Source identified by explicit catalog/year fixture and expected checksum; no modification of original material.
- Correct counts, choice positions, sections/variants, passage associations, and source/page geometry for the **actual** fixture.
- Unexpected/ambiguous source tokens or cells surfaced as warnings/errors rather than corrected invisibly.
- Synthetic/source-independent tests plus source-conditional real integration tests; missing local source skips only source-specific tests.
- Deterministic output (byte identity), verified manifest, and no full generated dataset committed.
- `uv lock --check`, `uv run pytest`, `uv run ruff check .`, `uv run ruff format --check .`, and `git diff --check` pass.
- Scope-limited PR reviewed; design/decision/status docs updated when a contract changes.
- No source media or data-publication policy changes made implicitly.

## Parking lot / explicitly open

- LFS/public redistribution rights and whether to keep binary exam media in this public repository.
- Verified-vs-initial key precedence, special scoring semantics, and official source hierarchy.
- 1397–1399 glyph mapping reliability vs cell OCR.
- English ranges/booklet variants for unparsed exam years.
- Human review UI and a validated feedback rubric.
- Android persistence, privacy policy, telemetry opt-in, and scientifically credible learning evaluation.

Use GitHub Issues for scoped work and PRs for evidence; this file preserves the cross-cutting sequence.
