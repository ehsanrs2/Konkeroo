# Corpus-driven vocabulary selection and contextual instruction

Research/design proposal, 2026-12-02. Tracking #138, parent #95.
Baseline: merged #137, main `c5efc0f685a5bc4a28f4cf359ec5ffead5897bb6`. Owner requested priority by repeated
words in passages and options, meaningful thematic grouping, and related
evidence-based approaches. This is a targeted narrative literature review,
not a systematic review, empirical corpus ranking or efficacy evaluation.
The private V2-to-V3 continuity smoke remains pending.

## Evidence register

| Evidence | Implication and boundary |
| --- | --- |
| [Nation, goals of vocabulary learning (2022)](https://www.cambridge.org/core/books/learning-vocabulary-in-another-language/goals-of-vocabulary-learning/B284DB07DF9F72CF477C6A01E28B02C2); [Applications of word lists in second language learning and teaching](https://www.cambridge.org/core/journals/language-teaching/article/applications-of-word-lists-in-second-language-learning-and-teaching/018A06D3CC7E10CDAFAC70A3367F1E29) | Match lexical selection to learner needs and target texts. Frequency, range and dispersion are established list-construction criteria; not evidence for a specific exam weighting. |
| [Gries (2008), Dispersions and adjusted frequencies](https://doi.org/10.1075/ijcl.13.4.02gri); [Brysbaert & New (2009)](https://pubmed.ncbi.nlm.nih.gov/19897807/) | Distinguish occurrence frequency and distribution across contexts. Lexical processing findings do not establish learning gain or future exam relevance. |
| [Uchihara, Webb & Yanagisawa (2019), repetition meta-analysis](https://eric.ed.gov/?id=EJ1224114) | 26 studies, 1,918 participants; mean correlation r=.34 for encounters and incidental learning. Not a causal effect size or a universal required number of repetitions. |
| [Gardner & Davies (2014), Academic Vocabulary List](https://doi.org/10.1093/applin/amt015); [Keyword analysis](https://www.cambridge.org/core/books/abs/cambridge-handbook-of-english-corpus-linguistics/keyword-analysis/361BB9AD82CC3743CF9DB4078E1C2A52) | Domain specificity and dispersion matter. External general/academic reference lists are candidate features only, not a substitute for exam evidence. Verify licenses, release versions and comparability before importing. |
| [Tinkham (1997)](https://doi.org/10.1191/026765897672376469); [Rice & Tokowicz (2020), adult L2 laboratory review](https://doi.org/10.1017/S0272263119000500) | Thematic association may help elaboration; concurrent presentation of very similar meanings can interfere. Laboratory findings need contextual validation. |
| [Li et al. (2026), multilevel semantic clustering meta-analysis](https://doi.org/10.1016/j.system.2026.104141); [Tohoku University summary, 2026-09-16](https://www.intcul.tohoku.ac.jp/en/news/article/465) | 27 studies: temporary learning-stage interference but no strong evidence of worse final outcomes; context and training duration moderate effects. Immediate pooled estimate g=.01 (95% CI -.25 to .26), not proof of equivalence. Do not prohibit synonyms categorically; compare staged and simultaneous contextual practice. |
| [Pagán & Nation (2019)](https://doi.org/10.1111/cogs.12705); [Effects of contextual diversity on incidental vocabulary learning (2026)](https://www.cambridge.org/core/journals/studies-in-second-language-acquisition/article/effects-of-contextual-diversity-on-incidental-vocabulary-learning/F83A1EB55404E2E07FDC1695B0BC2BAE) | Vary contexts without changing the target sense. Recent L2 study of 124 learners suggests small possible recognition benefits; effects depend on prior knowledge, and recall gains are not established by recognition alone. |
| [Schmitt & Carter (2000), narrow reading](https://eric.ed.gov/?id=EJ605134) | Related texts can reduce lexical load and recycle relevant words. Progress to broader contexts to assess transfer; corpus analysis is not proof of retention. |
| [Schmitt, Jiang & Grabe (2011)](https://doi.org/10.1111/j.1540-4781.2011.01146.x) | Lexical coverage relates to academic reading comprehension; approximately 98% is a useful target in the studied context, not a universal threshold or guarantee of comprehension. |
| [Nation (2022), knowing a word](https://doi.org/10.1017/9781009093873.003); [word parts](https://www.cambridge.org/core/books/abs/learning-vocabulary-in-another-language/word-parts/0625C423573B1638BD746BE3C0983693); [appropriate lexical counting unit](https://academic.oup.com/applij/article-abstract/43/3/596/6007782) | Separate form, meaning and use; distinguish inflections and derivations, POS and sense. Knowing one broad word-family member does not establish knowledge of all others. |
| [Li & Lei (2024), collocation instruction meta-analysis](https://doi.org/10.1515/iral-2021-0218) | 17 studies, 3,859 participants, positive pooled effect; explicit instruction stronger in moderator analysis. Not evidence of the same magnitude in Konkeroo. |
| [Laufer/Hulstijn involvement load meta-analysis (2021)](https://doi.org/10.1111/lang.12444); [Nation, Four Strands (2007)](https://doi.org/10.2167/illt039.0) | Combine deliberate recall, meaningful input, contextual selection/use and fluency. Need/search/evaluation are useful task-design concepts, not a guarantee that every longer task is better. Exam-focused receptive needs may justify a different allocation than a general language course. |

## Baseline and distinction

Adaptive-v1 already uses due-first scheduling, worst recent self-rating
in the cluster, descending curated distinct-question source count,
cluster diversity and exact prompt duplicate deferral. Source count
is not exhaustive token frequency. Existing 430 questions, 1391–1405,
902 units and 797 eligible units are documented in the roadmap, not
recounted in this research. 105 gated units remain excluded from
practice. A word's appearance in a distractor is not a correct key.
No frequency table, ranking model or thematic graph has been computed.

## Proposed local corpus profile (first implementation)

Read the exact immutable pinned private content and its documented source
records; inspect schema and source authority before coding. Produce a
separate versioned private sidecar, no database changes (#96 deferred).
Keep original token and source provenance; normalize case only when
safe, use auditable lemma/POS candidates, retain unresolved ambiguity.
Separate wordform, lemma/POS, reviewed sense and phrase identities.
Do not collapse different senses or award mastery of related items.
Use reviewed mappings to current eligible learning-unit revisions;
unknown mapping remains unknown, no automatic new eligible unit.

Count each unique source passage once, not once per linked question.
Distinguish stems, target spans, options, cloze blank/option roles,
passages and reviewed answer-critical spans. Deduplicate editions and
shared passages using source provenance, not text equality alone.
Record total/role counts, denominators, distinct questions, texts,
years, sections, and year/section distribution. Preserve missing data
and coverage warnings. Exclude assistant-generated explanations and
translations from exam occurrence counts. Keep descriptive occurrences
distinct from eligible teaching evidence; unresolved sources must not
supply confirmed correct-option labels or bypass eligibility. Show
unverified-option presence separately. Review answer-critical labels
and thematic sense/phrase links explicitly, never infer from a key alone.

Use raw and normalized frequency, distinct-year and document range,
and an auditable dispersion measure (e.g. DP using relative section
sizes). Small corpus and sparse counts require conservative thresholds.
For domain keyness compare compatible general/academic reference
corpora using normalized rates and minimum support; report uncertainty.
TF-IDF can surface document-specific topic candidates but is not a
global learning-utility score: inverse document frequency penalizes
broadly distributed words. No imported corpus or NLP dependency until
licensing, versioning and accuracy reviewed.

Classify content words, ordinary function words, discourse/logical
markers, technical/academic items and multiword expressions. Do not
discard stopwords globally: negation, contrast, concession, condition
and quantification may determine answers. Use an explicit role-based
teaching distinction, not a stopword blacklist. Include collocations
with sufficient support and human-readable sense checks; raw association
scores can over-rank rare pairs.

## Candidate new-item selection (not runtime policy)

Keep eligibility and due-first behavior as hard constraints. Separate
corpus relevance from learner need and teaching format. Compare:
A: existing adaptive-v1; B: distinct-year/question range and normalized
role frequency; C: B plus dispersion and reviewed answer-critical
roles; D: C plus learner need and contextual diversity. Frequency-only
and source-count-only comparisons are useful baselines. Candidate
weights and thresholds are tunable engineering hypotheses, not research
constants. Report separate features and reasons; do not silently
change ordering, review intervals, history or achievements. Missing
signals require explicit fallback, not invented zeros. Ensure rare
but answer-critical or foundational vocabulary can enter the queue.

## Instruction design

Introduce small thematic groups of complementary concepts, e.g.
environment: emissions, pollution, renewable, reduce. Use short
reviewed passages with sufficient familiar vocabulary, then vary topic
and syntax while retaining sense. Compare near synonyms and confusing
distractors after initial learning, with discriminating contexts;
do not impose a universal semantic-grouping ban. Use word-family
links and productive morphology exercises without merging scores.
Teach phrases/collocations as separate objects where useful. Progress
from form-meaning recall to sentence completion, contrast, paraphrase,
and unseen reading/cloze. Keep unaided recall, recognition and
self-ratings separate. Use existing retrieval/spacing and adaptive
review; no speed-based rewards. Examples here are illustrative, not
asserted corpus hits.

## Evaluation sequence and boundaries

1. Inspect private schema, provenance and source coverage. Build
   source-independent synthetic tests for duplicated passages, variants,
   polysemy, morphology, missing roles, unresolved keys and logical
   markers. Verify pins, private output, unchanged input hashes.
2. Run local descriptive profile; report aggregate coverage and
   candidate priorities. Audit sampled tags and role counts.
3. Compare ranking policies on equal top-K budgets using chronological
   splits (e.g. 1391–1401 development, 1402–1403 validation, 1404–1405
   retrospective test; adapt only for documented coverage issues).
   Exclude future-year source counts and any derived labels/mappings
   informed by test years from model fitting. Since the historical
   corpus has already been inspected, these are retrospective checks,
   not genuinely unseen exams; reserve future unseen material for
   independent evaluation. Report lexical/sense coverage, distinct
   tested-target coverage, section-specific results and sensitivity;
   not predicted exam score.
4. Only after owner review, add an opt-in alternative new-item policy.
   Compare delayed recall and fresh context transfer at matched time,
   exposure and difficulty (1/7/30-day candidate probes), separate
   practice benefit from engagement. Avoid leakage via related words,
   repeated test cues or held-out answers. No fixed mandatory group
   size, ranking weights or proficiency threshold asserted.
5. Keep existing private revision continuity smoke and later rubric
   expansion as distinct tasks. No changes to database, original
   corpus, learner data, scoring authority, eligibility, scheduler, XP,
   Android or publication. D-010 unchanged; #95 and #97 open.


## Owner instruction requirement (2026-12-03)

[Context-first study and morphological instruction](M4_CONTEXT_MORPHOLOGY.md)
(#156) extends this design: meaningful reviewed sentences are required
for new vocabulary lessons, with explicit prefix/base/suffix instruction
where valid and separate evidence for contextual and morphological transfer.
The existing corpus ranking benchmark remains descriptive; it does not
establish teaching efficacy.
