"""Deterministic lesson-context shortlist heuristics, not semantic assessment."""

import re
from collections import defaultdict

from english_exam.m4_context_bank import TOKEN

VERSION = "tatoeba-lesson-context-heuristics-v1"
STOP_WORDS = frozenset(
    {
        "a",
        "an",
        "the",
        "and",
        "or",
        "but",
        "if",
        "then",
        "as",
        "at",
        "by",
        "for",
        "from",
        "in",
        "into",
        "of",
        "on",
        "onto",
        "to",
        "with",
        "without",
        "is",
        "am",
        "are",
        "was",
        "were",
        "be",
        "been",
        "being",
        "do",
        "does",
        "did",
        "have",
        "has",
        "had",
        "can",
        "could",
        "may",
        "might",
        "must",
        "shall",
        "should",
        "will",
        "would",
        "it",
        "its",
        "this",
        "that",
        "these",
        "those",
        "i",
        "me",
        "my",
        "we",
        "us",
        "our",
        "you",
        "your",
        "he",
        "him",
        "his",
        "she",
        "her",
        "they",
        "them",
        "their",
        "there",
        "here",
        "not",
        "no",
        "so",
        "very",
    }
)
BOUNDARY = re.compile(r"[.!?][\"'’”]*\s+")


def _content(text, target):
    return {token.lower() for token in TOKEN.findall(text)} - STOP_WORDS - {target}


def _features(text, target, reference):
    length = len(TOKEN.findall(text))
    content = _content(text, target)
    overlap = sorted(content & reference)
    multiple = bool(BOUNDARY.search(text.strip()))
    # Deliberately coarse, inspectable proxies, not calibrated quality scores.
    length_points = 30 if 7 <= length <= 16 else 20 if 4 <= length <= 24 else 0
    components = {
        "length_points": length_points,
        "reference_overlap_points": min(45, 15 * len(overlap)),
        "boundary_points": 0 if multiple else 15,
        "context_token_points": min(10, 2 * len(content)),
    }
    return (
        {
            "token_count": length,
            "shared_reference_tokens": overlap,
            "possible_multiple_sentences": multiple,
            "components": components,
            "base_score": sum(components.values()),
        },
        content,
    )


def _similarity(left, right):
    union = left | right
    return 100 * len(left & right) // len(union) if union else 0


def rank_lessons(ledger, candidates, limit):
    """Score every eligible row against each matching draft before applying its cap."""
    by_word = defaultdict(list)
    for candidate in candidates:
        by_word[candidate["headword"]].append(candidate)

    rankings = []
    retained = set()
    for lesson in sorted(ledger["lesson_drafts"], key=lambda item: item["lesson_id"]):
        word = lesson["headword"]
        ident = lesson["lesson_id"]
        reference = _content(lesson["study_en"], word) | _content(lesson["practice_en"], word)
        pool = []
        for candidate in by_word[word]:
            english = candidate["english"]
            features, content = _features(english["text"], word, reference)
            pool.append((english["sentence_id"], features, content))
        pool_size = len(pool)
        choices = []
        selected_contexts = []

        def order(item, contexts=selected_contexts):
            sentence_id, features, content = item
            similarity = max((_similarity(content, prior) for prior in contexts), default=0)
            penalty = 30 * similarity // 100
            return (-features["base_score"] + penalty, sentence_id)

        while pool and len(choices) < limit:
            best = min(pool, key=order)
            pool.remove(best)
            sentence_id, features, content = best
            penalty = order(best)[0] + features["base_score"]
            selected_contexts.append(content)
            retained.add((word, sentence_id))
            choices.append(
                {
                    "rank": len(choices) + 1,
                    "sentence_id": sentence_id,
                    **features,
                    "diversity_penalty": penalty,
                    "ranking_score": features["base_score"] - penalty,
                    "sense_status": "UNVERIFIED_CONTEXT_PROXY_ONLY",
                }
            )
        rankings.append(
            {
                "lesson_id": ident,
                "headword": word,
                "eligible_pool_count": pool_size,
                "shortlist_count": len(choices),
                "shortlist": choices,
                "status": "NEEDS_SEMANTIC_AND_RIGHTS_REVIEW",
                "selected_sense_id": None,
            }
        )
    return rankings, retained
