"""Provisional lexical evidence, not word sense disambiguation."""

from english_exam.m4_context_bank import TOKEN
from english_exam.m4_tatoeba_pedagogical_ranker import rank_lessons

VERSION = "tatoeba-sense-evidence-v1"


def evidence(text, positive, competing):
    """Match contiguous token phrases; conflicting evidence never passes."""
    tokens = tuple(token.lower() for token in TOKEN.findall(text))

    def matches(phrases):
        found = []
        for phrase in phrases:
            parts = tuple(TOKEN.findall(phrase.lower()))
            if parts and any(
                tokens[i : i + len(parts)] == parts for i in range(len(tokens))
            ):
                found.append(phrase)
        return sorted(set(found))

    supporting = matches(positive)
    opposing = matches(competing)
    if supporting and opposing:
        status = "CONFLICT"
    elif opposing:
        status = "COMPETING"
    elif supporting:
        status = "SUPPORT_ONLY"
    else:
        status = "INSUFFICIENT"
    return {"status": status, "supporting": supporting, "opposing": opposing}


def rank_senses(ledger, candidates, profiles, limit):
    """Use explicit per-lesson profiles; missing profiles abstain."""
    lessons = {row["lesson_id"]: row for row in ledger["lesson_drafts"]}
    if set(profiles) - set(lessons):
        raise ValueError("Unknown lesson in evidence profiles")
    rankings = []
    retained = set()
    for ident, lesson in sorted(lessons.items()):
        profile = profiles.get(ident)
        pool = [row for row in candidates if row["headword"] == lesson["headword"]]
        eligible = []
        diagnostics = {}
        counts = dict.fromkeys(("SUPPORT_ONLY", "CONFLICT", "COMPETING", "INSUFFICIENT"), 0)
        for row in pool:
            result = evidence(
                row["english"]["text"],
                profile["positive"] if profile else [],
                profile["competing"] if profile else [],
            )
            counts[result["status"]] += 1
            if result["status"] == "SUPPORT_ONLY":
                eligible.append(row)
                diagnostics[row["english"]["sentence_id"]] = result
        ranked, keys = rank_lessons({"lesson_drafts": [lesson]}, eligible, limit)
        ranking = ranked[0]
        ranking["profile_present"] = profile is not None
        ranking["structural_pool_count"] = len(pool)
        ranking["evidence_counts"] = counts
        for choice in ranking["shortlist"]:
            choice["lexical_evidence"] = diagnostics[choice["sentence_id"]]
        rankings.append(ranking)
        retained.update(keys)
    return rankings, retained
