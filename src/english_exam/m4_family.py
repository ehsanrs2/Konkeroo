"""One private, unscheduled word-family activity per opt-in session."""

import hashlib
import json
from collections import defaultdict

from english_exam.m4_context_bank import TOKEN
from english_exam.m4_context_catalog import RESOURCES

VERSION = "family-preview-v1"


def build(entries):
    analyses = defaultdict(set)
    for entry in entries:
        m = entry.lesson["morphology"]
        if m:
            analyses[m["form"]].add((m["base"], m["position"], m["affix"]))
    result = []
    for entry in entries:
        row = entry.lesson
        m = row["morphology"]
        if row["morphology_status"] != "reviewed_step" or not m or len(analyses[m["form"]]) != 1:
            continue
        base, written, affix, target = (m[k] for k in ("base", "written_base", "affix", "form"))
        composed = affix + written if m["position"] == "prefix" else written + affix
        text = row["practice"]
        start, end = row["practice_span"]
        masked = text[:start] + "____" + text[end:]
        if (
            not all(x.isascii() and x.isalpha() for x in (base, written, affix, target))
            or m["position"] not in ("prefix", "suffix")
            or composed != target
            or target != row["target"]
            or text[start:end].lower() != target
            or target in masked.lower()
            or base == target
        ):
            raise ValueError("Invalid transformation or exposed answer")
        item = {
            "unit": list(entry.unit.key),
            "source_question_id": row["source_question_id"],
            "pos": row["pos"],
            "masked": masked,
            "step": m,
            "translation": row["practice_fa"],
            "probe": entry.transfer,
        }
        item["revision"] = hashlib.sha256(
            json.dumps([VERSION, RESOURCES, item], sort_keys=True).encode()
        ).hexdigest()
        result.append(item)
    return result


def assess(response, expected):
    if response == ":skip":
        return "unknown"
    return "matched" if response.strip().casefold() == expected.casefold() else "mismatch"


def practice(items, store, learner, read, write, clock):
    mode = read("Private morphology preview (:form, :infer or Enter to finish): ").strip()
    if mode not in (":form", ":infer"):
        return
    history = store.family_history(learner)
    now = clock()
    latest = {rev: (outcome, at) for rev, kind, outcome, at in history if kind == "form"}
    exposed = {rev for rev, kind, _, _ in history if kind == "exposure"}

    exposed.update(store.displayed_words(learner))
    prior_probes = {
        (r.artifact_sha256, r.unit_id)
        for r in store.contextual_history(learner)
        if r.activity == "transfer"
    }
    last_base = next(
        (
            x["step"]["base"]
            for rev, kind, _, _ in reversed(history)
            if kind == "form"
            for x in items
            if x["revision"] == rev
        ),
        None,
    )

    def priority(item):
        outcome, at = latest.get(item["revision"], ("", 0))
        return (
            0 if outcome in ("unknown", "mismatch") else 2 if outcome else 1,
            item["step"]["base"] == last_base,
            at,
            item["unit"],
        )

    choices = []
    for item in items:
        rev = item["revision"]
        if mode == ":infer":
            if (
                tuple(item["unit"]) not in prior_probes
                and item["probe"]
                and word_id(item["probe"]["target"]) not in exposed
            ):
                choices.append(item)
        elif rev not in latest or now - latest[rev][1] >= 86400:
            choices.append(item)
    if not choices:
        write("No available family activity.")
        return
    item = min(choices, key=priority)
    rev = item["revision"]

    def show(text):
        store.family_save(
            learner,
            [(word_id(w), "exposure", "shown") for w in sorted(set(TOKEN.findall(text.lower())))],
            clock(),
        )
        write(text)

    def ask(prompt):
        while True:
            answer = read(prompt + " (:skip or :quit): ").strip()
            if answer:
                return answer

    write("Provisional practice. Prior exposure outside this activity is unknown.")
    if mode == ":infer":
        probe = item["probe"]
        show(probe["sentence"])
        response = ask("Infer the contextual meaning of " + probe["target"])
        if response == ":quit":
            return
        show(probe["meaning_fa"])
        show(probe["translation_fa"])
        show(probe["explanation_fa"])
        outcome = (
            "unknown" if response == ":skip" else ask("Self-report recalled, partial or missed")
        )
        if outcome == ":skip":
            outcome = "unknown"
        if outcome in ("unknown", "recalled", "partial", "missed"):
            store.family_save(learner, [(rev, "inference_self_report", outcome)], clock())
        return
    m = item["step"]
    show(item["masked"])
    show(f"Base {m['base']} | target category {item['pos']}")
    response = ask("Produce the English form")
    if response == ":quit":
        return
    part = ask("Identify the " + m["position"])
    if part == ":quit":
        return
    form = assess(response, m["form"])
    component = assess(part.strip("-"), m["affix"])
    store.family_save(learner, [(rev, "form", form), (rev, "affix", component)], clock())
    write(f"Reference form: {form}. Affix: {component}. Other wordings remain ungraded.")
    show(f"{m['form']} | {m['base']} → {m['written_base']} | {m['position']} {m['affix']}")
    show(m["meaning_fa"])
    show(m["review_note"])
    show(item["translation"])


def word_id(word):
    return hashlib.sha256(word.casefold().encode()).hexdigest()
