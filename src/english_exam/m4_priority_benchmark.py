"""Chronological surface-form coverage benchmark, not a learner ranking policy."""

import argparse
import hashlib
import json
import os
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

from english_exam.m4_corpus_profile import profile, tokens
from english_exam.m4_lexical_profile import FUNCTION

VERSION = "surface-priority-benchmark-v1"
SPLITS = {"development": (1391, 1401), "validation": (1402, 1403), "test": (1404, 1405)}
BUDGETS = (50, 100, 250, 500)
POLICIES = (
    "frequency",
    "year_range",
    "dispersion_adjusted",
    "direct_question_range",
    "exam_option_frequency",
    "exam_option_year_range",
)
TARGETS = ("all", "passages", "vocabulary_cloze_options", "vocabulary_options")


def _exam_option(section, role):
    return role == "option" and section in ("vocabulary", "cloze")


def rank(documents, excluded=frozenset()):
    """Use development documents only; all scores are exact integer comparisons."""
    freq = Counter()
    year_totals = Counter()
    year_counts = defaultdict(Counter)
    questions = defaultdict(set)
    option_counts = Counter()
    option_years = defaultdict(set)
    for year, section, role, question, text in documents:
        counts = Counter(word for word in tokens(text) if word not in excluded)
        freq.update(counts)
        year_totals[year] += sum(counts.values())
        for word, count in counts.items():
            year_counts[word][year] += count
            if question is not None:
                questions[word].add((year, question))
            if _exam_option(section, role):
                option_counts[word] += count
                option_years[word].add(year)
    total = sum(freq.values())
    scores = {policy: {} for policy in POLICIES}
    for word, count in freq.items():
        adjusted = 2 * total * count - sum(
            abs(year_counts[word][year] * total - size * count)
            for year, size in year_totals.items()
        )
        scores["frequency"][word] = (count,)
        scores["year_range"][word] = (len(year_counts[word]), count)
        scores["dispersion_adjusted"][word] = (adjusted, count)
        scores["direct_question_range"][word] = (len(questions[word]), count)
        scores["exam_option_frequency"][word] = (option_counts[word], count)
        scores["exam_option_year_range"][word] = (
            len(option_years[word]),
            option_counts[word],
            count,
        )
    return {
        policy: sorted(freq, key=lambda word: (*(-n for n in scores[policy][word]), word))
        for policy in POLICIES
    }


def _targets(documents, excluded):
    result = {target: Counter() for target in TARGETS}
    for _, section, role, _, text in documents:
        counts = Counter(word for word in tokens(text) if word not in excluded)
        result["all"].update(counts)
        if role == "passage":
            result["passages"].update(counts)
        if _exam_option(section, role):
            result["vocabulary_cloze_options"].update(counts)
        if role == "option" and section == "vocabulary":
            result["vocabulary_options"].update(counts)
    return result


def _coverage(counts, selected):
    return {
        "covered_tokens": sum(counts[word] for word in selected),
        "covered_types": sum(word in counts for word in selected),
    }


def evaluate(documents):
    partitions = {name: [] for name in SPLITS}
    for row in documents:
        for name, (start, end) in SPLITS.items():
            if start <= row[0] <= end:
                partitions[name].append(row)
                break
        else:
            raise ValueError("Source year outside benchmark")
    if any(not rows for rows in partitions.values()):
        raise ValueError("Empty benchmark partition")
    scopes = {}
    for scope, excluded in (("all_forms", frozenset()), ("without_function_hints", FUNCTION)):
        rankings = rank(partitions["development"], excluded)
        available = set(rankings["frequency"])
        evaluation = {}
        for split in ("validation", "test"):
            targets = _targets(partitions[split], excluded)
            denominators = {
                target: {
                    "tokens": sum(counts.values()),
                    "types": len(counts),
                    "development_ceiling": _coverage(counts, available),
                }
                for target, counts in targets.items()
            }
            results = {}
            for policy, words in rankings.items():
                results[policy] = {
                    str(budget): {
                        "selected_types": min(budget, len(words)),
                        "coverage": {
                            target: _coverage(counts, set(words[:budget]))
                            for target, counts in targets.items()
                        },
                    }
                    for budget in BUDGETS
                }
            evaluation[split] = {"denominators": denominators, "policies": results}
        scopes[scope] = {"development_types": len(available), "evaluation": evaluation}
    return {
        "version": VERSION,
        "partitions": {
            name: {"years": sorted({row[0] for row in rows}), "documents": len(rows)}
            for name, rows in partitions.items()
        },
        "scopes": scopes,
    }


def benchmark(content: Path, pin: str) -> dict:
    source = profile(content, pin)
    blob = content.read_bytes()
    if hashlib.sha256(blob).hexdigest() != pin:
        raise ValueError("Content digest mismatch")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(blob)
        con.execute("PRAGMA query_only=ON")
        documents = con.execute(
            """
            SELECT year, section, 'stem', question_number, stem
            FROM exam_question WHERE section != 'cloze'
            UNION ALL
            SELECT o.year, q.section, 'option', o.question_number, o.body
            FROM exam_option o JOIN exam_question q USING (year, question_number)
            UNION ALL
            SELECT year, kind, 'passage', NULL, body FROM exam_passage
            """
        ).fetchall()
    finally:
        con.close()
    if len(documents) != sum(source["role_documents"].values()):
        raise ValueError("Source document count mismatch")
    return {**evaluate(documents), "snapshot_sha256": pin, "surface_version": source["version"]}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    parser.add_argument("--content-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = benchmark(args.content, args.content_sha256)
        data = json.dumps(result, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(
            f"Priority benchmark failed ({type(exc).__name__}); check private inputs.\n"
        )
        return 1
    print("Surface priority benchmark complete; no runtime ranking change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
