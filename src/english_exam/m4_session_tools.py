"""Private display evidence, workload estimates and contextual phrase practice."""

import hashlib
import json
import re

from english_exam.m4_family import word_id


def tracked(store, learner, write, clock, kind, revision):
    def display(text):
        tokens = {word_id(w) for w in re.findall("[A-Za-z]+", text)}
        store.display_event(learner, kind, revision, word_id(text), sorted(tokens), clock())
        write(text)

    return display


def budget(planned, seconds, types):
    if type(seconds) is not int or seconds <= 0:
        raise ValueError("Positive study seconds required")
    remaining = seconds
    for i, (artifact, unit, category) in enumerate(planned):
        cost = {
            "MEANING_RECALL": 30,
            "SEMANTIC_CONTRAST": 50,
            "CONTEXT_COMPLETION": 60,
            "GRAMMAR_APPLICATION": 60,
            "STRATEGY_PRACTICE": 90,
        }.get(types.get((artifact, unit)), 60)
        if category == "New":
            cost += 30
        if cost > remaining:
            return planned[:i], remaining
        remaining -= cost
    return planned, remaining


def phrases(entries):
    result = []
    for entry in entries:
        row = entry.lesson
        for pattern in ("strive to", "disapproval of", "imbalance"):
            if row["target"] != pattern.split()[0]:
                continue
            study, practice = row["study"], row["practice"]
            if pattern == "imbalance":
                if (
                    "imbalance in " not in study.lower()
                    or "imbalance between " not in practice.lower()
                ):
                    continue
                pattern = "imbalance between"
            elif pattern + " " not in study.lower() or pattern + " " not in practice.lower():
                continue
            start = practice.lower().index(pattern)
            item = {
                "unit": list(entry.unit.key),
                "source": row["source_question_id"],
                "origin": row["origin"],
                "study": study,
                "study_fa": row["study_fa"],
                "answer": pattern,
                "prompt": practice[:start]
                + row["target"]
                + " ____"
                + practice[start + len(pattern) :],
                "feedback": practice,
                "translation": row["practice_fa"],
            }
            item["revision"] = hashlib.sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()
            result.append(item)
    return result


def phrase_practice(items, store, learner, read, write, clock):
    if read("Optional phrase completion (:phrase or Enter to finish): ").strip() != ":phrase":
        return
    history = store.phrase_history(learner)
    latest = {rev: (outcome, at) for rev, outcome, at in history}

    def rank(item):
        outcome, at = latest.get(item["revision"], ("", 0))
        return (bool(outcome), outcome == "matched", at, item["revision"])

    item = min(items, key=rank)
    display = tracked(store, learner, write, clock, "phrase", item["revision"])
    if item["revision"] not in latest:
        display(item["study"])
        display(item["study_fa"])
    display(item["prompt"])
    response = read("Missing word (:skip or :quit): ").strip().casefold()
    if not response or response == ":quit":
        return
    outcome = (
        "unknown"
        if response == ":skip"
        else "matched"
        if response == item["answer"].split()[-1]
        else "unassessed"
    )
    store.save_phrase(learner, item["revision"], outcome, clock())
    write("Provisional phrase reference: " + outcome)
    feedback = tracked(store, learner, write, clock, "phrase_feedback", item["revision"])
    feedback(item["feedback"])
    feedback(item["translation"])
