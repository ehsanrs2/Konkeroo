# Context-first vocabulary and morphological instruction

Owner decision 2026-12-03, tracking #156, parent #95. Follows merged
#155 (main `c14f1bac4e92dbc88e485bb7d1dedf5596200458`). This is a product requirement and staged
instruction design, not an implemented learning mode or efficacy claim.

## Owner requirements

- Every new vocabulary study lesson must present the target in at least
  one meaningful, reviewed sentence. A bare word and translation are
  insufficient as a complete lesson.
- Teach prefixes, bases/roots and suffixes as an explicit curriculum
  and in the context of relevant words. Include morphology in study,
  practice and spaced review. Explain meaning and grammatical function
  where the analysis is valid; never force a decomposition.
- English remains the default interface; retain Persian meanings,
  sentence translations and explanations when educationally useful.
- Preserve active recall: isolated form–meaning retrieval may be used
  as a supplementary assessment, not as the complete study experience.
  Existing V1/V2 practice and historical evidence are not silently changed.

## Evidence and boundaries

| Research | Instruction implication and limitations |
| --- | --- |
| [Bauer & Nation (1993), Word Families](https://doi.org/10.1093/ijl/6.4.253); [Nation and Bauer teaching resources](https://www.wgtn.ac.nz/lals/resources/paul-nations-resources/word-parts) | Prioritize affixes by frequency, regularity, productivity, predictability and learner knowledge, not just string matches. A broad word family is not a single learned meaning. |
| [Development of vocabulary and morphological awareness in college EFL learners](https://www.cambridge.org/core/journals/applied-psycholinguistics/article/abs/development-of-vocabulary-and-morphological-awareness-a-longitudinal-study-with-college-efl-students/C205352164BFC394BF960FCA53AF20DC) | Longitudinal evidence shows differences across learners, morphological tasks, spelling/sound changes and suffix types. Do not assume learners automatically infer derivatives. |
| [Suzuki (2026), English prefix learning](https://doi.org/10.1177/13621688251407314) | In 56 Japanese university learners, adding an example word helped immediate inference for semantically transparent novel prefixed words, not general prefix-meaning recall; both groups retained little prefix knowledge after a week. Teach transparent examples and evaluate spaced retention and transfer, not assume a universal benefit. |
| [van den Broek et al. (2022), vocabulary during reading](https://doi.org/10.1111/cogs.13135) | Both inference-rich and retrieval contexts improved retention versus no story exposure in two experiments; inference outperformed retrieval in experiment 1 and did not differ significantly from retrieval with feedback in experiment 2. Context and intentional recall can complement each other; no universal superiority. |
| [Chen, Miller & Ke (2026), contextual diversity meta-analysis](https://doi.org/10.1017/S0142716426100691) | Review of 20 studies reports a pooled behavioral effect d=.44, but only three studies specifically targeted L2; diverse contexts are a useful candidate, not an established effect size for adult Konkeroo learners. |
| [Vocabulary instruction systematic review (2025)](https://doi.org/10.3390/educsci15030262) | Include morphological and contextual strategies; findings from English learners in varied educational settings require validation for this exam population. |

This targeted review is not systematic. No new corpus statistics,
validated weights, effect sizes for this product or universal optimal
number of example sentences are claimed.

## Proposed lesson contract

The identity is an existing eligible unit revision and reviewed target
sense/POS, not a bare spelling. Store teaching material as a separate
versioned private sidecar, pinned to the content and mapping revisions.
An initial study card requires one informative, natural English sentence
with an exact target span, sense/POS-consistent Persian gloss, and
optional Persian sentence translation. Prefer a suitable reviewed exam
sentence when available; distinguish source-derived excerpts from
original authored practice sentences with explicit provenance. Preserve
original text and never silently correct it. An unsuitable source
sentence is not a teaching model. Authored examples require review;
do not claim they appeared in an exam. A future complete card should
offer multiple same-sense contexts, including one general and one
domain-relevant example where useful; do not force unnatural domain
examples. Avoid unnecessarily difficult surrounding words. Different
senses have separate examples. New context prompts must not expose
the answer or an explanation before an intended retrieval attempt.

Morphology: record explicit base/root, prefix/suffix sequence, component
roles and meaning, grammatical category changes, and transparency
(transparent / partially transparent / opaque / unresolved). Distinguish
bound roots, allomorphs, spelling changes, inflection and derivation.
A valid analysis may have no affix. For an unresolved or opaque form,
say so; never invent segmentation. Check meaning in the full sentence,
not only in the component glosses. Related words retain separate
identities and evidence. No automatic mastery or recognition transfer.

Affix curriculum: start with common productive, transparent patterns
such as negative un-, repetition re-, mis-, inter-, and nominal/adjectival
suffixes -tion, -ment, -able, -less and -ful. These are illustrative
candidates, not a ranked list extracted from the private corpus.
Track distinct reviewed bases, source-supported derived forms, range,
semantic transparency and learner need before prioritization.
Teach multiple examples and counterexamples (e.g. understand does not
mean standing underneath); do not infer a morpheme from a substring.
Meaning of an affix is sense-specific (e.g. un- can express negation or
reversal). Use word families, topic links and collocations as
complementary cues without merging learning evidence.

## Original illustrative lesson (not from the exams)

Target: unpredictable (adjective), غیرقابل پیش‌بینی.
Structure: un- (negative) + predict (base verb) + -able
(capable of being); composition is transparent here.

Study: The system's behavior became unpredictable under heavy load.
Persian: رفتار سیستم تحت بار سنگین غیرقابل پیش‌بینی شد.

Another context: The weather in the mountains is unpredictable.
Persian: آب‌وهوای کوهستان غیرقابل پیش‌بینی است.

Family: predict (verb), prediction (noun), predictable (adjective),
unpredictable (adjective). Do not grant knowledge of one from another.

Practice progression (illustrative, no new grading contract yet):
1. Read the study sentence, then reveal meaning and the analysis.
2. Retrieve the meaning in another sentence, without options first.
3. Identify the contribution of un- or -able, then reveal feedback.
4. Choose or produce the appropriate family member for a new sentence.
5. Infer the meaning of a previously unseen transparent derivative
   with a known affix; confirm in context and reveal explicit feedback.

Use separate evidence for bare meaning recall, contextual meaning,
morpheme knowledge, derivation/POS choice, novel-word inference and
recognition. A context that reveals the answer is not unaided recall.
Passive reading is exposure, not a completed mastery assessment.
Free production may admit many valid answers; use reviewed rubric
or unknown/self-rating, not exact-string rejection of valid synonyms.

## Bounded implementation and acceptance gates

1. First build a synthetic, context-first lesson pilot with original
   examples and explicit morphology, provenance, same-sense target
   spans and a clear reveal flow. No real learner store changes.
   Validate missing context, incorrect/ambiguous spans, opaque words,
   affix-free examples, wrong target identity, and answer leakage.
2. Build a separately pinned private lesson review for eligible units,
   preserving 105 gates, source authority and existing rubrics. Report
   missing/rejected examples explicitly. Units lacking reviewed material
   keep the legacy practice route; do not advertise bare recall as a
   complete new lesson. No unreviewed content or original exam media
   in Git. Expand only after usability and semantic review.
3. Shadow compare the existing new-item priority policy and candidates
   on identical learner state as planned in M4_UNIT_LEXICAL_PROFILE.md.
   Do not conflate corpus relevance with instructional readiness.
   Before opt-in runtime adoption, verify due-first scheduling, quotas,
   deduplication, learner isolation, fallback, historical evidence
   preservation and no automatic mastery of related words.
4. Test delayed retention and fresh sentence/derivative transfer
   (candidate 1/7/30-day probes), using matched time, exposure, initial
   knowledge, difficulty and counterbalanced concept blocks. Compare
   context-first with and without explicit morphological instruction;
   include supplemental form–meaning recall as a separate outcome.
   Avoid test contamination, repeated study cues and answer leakage.
   Record errors, unknowns, time and user burden separately; no causal
   inference from one learner or corpus coverage. Do not reward speed,
   self-rating or passive exposures.

No changes in this documentation step to runtime, database schema,
eligibility, scheduler, XP, grading, source data or learner data.
Private V2-to-V3 continuity smoke remains pending. #96 deferred,
D-010 unchanged, #95 and #97 open. Android downstream.
