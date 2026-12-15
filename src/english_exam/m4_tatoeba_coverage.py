"""Count exact and exploratory regular-inflection coverage without exporting texts."""

from collections import defaultdict

from english_exam.m4_context_bank import TOKEN

STAGES = (
    "exact_english_sentences",
    "exact_sentences_with_persian_link",
    "exact_sentences_with_forward_link",
    "direct_pairs",
    "license_incompatible_pairs",
    "missing_attribution_pairs",
    "blank_translation_pairs",
    "eligible_pairs",
    "invalid_context_pairs",
    "valid_pairs_before_cap",
    "capped_pairs",
    "selected_pairs",
    "variant_only_english_sentences",
    "variant_only_sentences_with_persian_link",
)


def _regular_forms(word, pos):
    """A deliberately incomplete spelling probe, not a morphological validator."""
    if pos not in {"noun", "verb"}:
        return set()
    consonant_y = len(word) > 1 and word.endswith("y") and word[-2] not in "aeiou"
    if consonant_y:
        plural = word[:-1] + "ies"
    elif word.endswith(("s", "x", "z", "ch", "sh")):
        plural = word + "es"
    else:
        plural = word + "s"
    forms = {plural}
    if pos == "verb":
        past = word[:-1] + "ied" if consonant_y else word + ("d" if word.endswith("e") else "ed")
        stem = word[:-1] if word.endswith("e") and not word.endswith("ee") else word
        forms.update((past, stem + "ing"))
    return forms


def _bottleneck(row):
    if row["selected_pairs"]:
        return "HAS_CANDIDATES"
    if not row["exact_english_sentences"]:
        return "NO_EXACT_ENGLISH_SENTENCE"
    if not row["exact_sentences_with_persian_link"]:
        return "NO_PERSIAN_LINK"
    if not row["exact_sentences_with_forward_link"]:
        return "REVERSE_LINK_ONLY"
    if not row["direct_pairs"]:
        return "NO_REQUIRED_DIRECT_LINEAGE"
    if not row["eligible_pairs"]:
        return "LICENSE_OR_ATTRIBUTION_FILTER"
    return "CONTEXT_FILTER"


class CoverageProbe:
    def __init__(self, targets, lessons):
        self.counts = {word: dict.fromkeys(STAGES, 0) for word in targets}
        self.forms = {word: set() for word in targets}
        for lesson in lessons:
            word = lesson["headword"]
            self.forms[word].update(_regular_forms(word, lesson["pos"]))
        self.variant_index = defaultdict(set)
        for word, forms in self.forms.items():
            for form in forms - {word}:
                self.variant_index[form].add(word)
        self.matches = {}
        self.variants = {}
        self.linked = set()
        self.forward = set()

    def record_word(self, word, stage):
        self.counts[word][stage] += 1

    def record_sentence(self, sentence_id, sentence):
        tokens = {match.group().lower() for match in TOKEN.finditer(sentence)}
        exact = tokens & self.counts.keys()
        variants = {
            word for token in tokens for word in self.variant_index.get(token, ())
        } - exact
        if exact:
            self.matches[sentence_id] = exact
            for word in exact:
                self.record_word(word, "exact_english_sentences")
        if variants:
            self.variants[sentence_id] = variants
            for word in variants:
                self.record_word(word, "variant_only_english_sentences")

    def record_link(self, sentence_id, *, forward):
        if sentence_id not in self.matches and sentence_id not in self.variants:
            return
        if sentence_id not in self.linked:
            self.linked.add(sentence_id)
            for word in self.matches.get(sentence_id, ()):
                self.record_word(word, "exact_sentences_with_persian_link")
            for word in self.variants.get(sentence_id, ()):
                self.record_word(word, "variant_only_sentences_with_persian_link")
        if forward and sentence_id not in self.forward:
            self.forward.add(sentence_id)
            for word in self.matches.get(sentence_id, ()):
                self.record_word(word, "exact_sentences_with_forward_link")

    def record_pair(self, sentence_id, stage):
        for word in self.matches.get(sentence_id, ()):
            self.record_word(word, stage)

    def report(self):
        return [
            {
                "headword": word,
                "exploratory_regular_forms": sorted(self.forms[word] - {word}),
                **row,
                "first_blocking_stage": _bottleneck(row),
            }
            for word, row in sorted(self.counts.items())
        ]
