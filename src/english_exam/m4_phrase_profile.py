"""Private repeated contiguous phrase candidates, not validated collocations."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

from english_exam.m4_corpus_profile import TOKEN, profile

VERSION = "exam-phrase-candidates-v1"


def phrases(text: str):
    """Yield 2–4 token windows separated only by spaces or tabs."""
    text = text.replace("’", "'").lower()
    run: list[str] = []
    end = 0
    for match in TOKEN.finditer(text):
        if not re.fullmatch(r"[ \t]+", text[end : match.start()]):
            run.clear()
        run.append(match.group())
        for size in range(2, min(len(run), 4) + 1):
            yield " ".join(run[-size:])
        run = run[-3:]
        end = match.end()


def phrase_profile(content: Path, pin: str) -> dict:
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
    counts = defaultdict(Counter)
    years = defaultdict(Counter)
    doc_ranges = Counter()
    passage_ranges = Counter()
    question_ranges = defaultdict(set)
    windows = Counter()
    for year, section, role, question, text in documents:
        key = f"{section}:{role}"
        for phrase, count in Counter(phrases(text)).items():
            counts[phrase][key] += count
            years[phrase][year] += count
            doc_ranges[phrase] += 1
            windows[str(phrase.count(" ") + 1)] += count
            if role == "passage":
                passage_ranges[phrase] += 1
            else:
                question_ranges[phrase].add((year, question))
    rows = [
        {
            "phrase": phrase,
            "length": phrase.count(" ") + 1,
            "count": sum(counts[phrase].values()),
            "role_counts": dict(sorted(counts[phrase].items())),
            "year_counts": dict(sorted(years[phrase].items())),
            "year_range": len(years[phrase]),
            "document_range": doc_ranges[phrase],
            "direct_question_range": len(question_ranges[phrase]),
            "passage_range": passage_ranges[phrase],
        }
        for phrase in sorted(counts)
        if doc_ranges[phrase] >= 2
    ]
    return {
        "version": VERSION,
        "snapshot_sha256": pin,
        "surface_version": source["version"],
        "minimum_document_range": 2,
        "documents": len(documents),
        "window_totals": dict(sorted(windows.items())),
        "observed_type_count": len(counts),
        "candidate_count": len(rows),
        "candidate_length_counts": dict(sorted(Counter(row["length"] for row in rows).items())),
        "candidates": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    parser.add_argument("--content-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = phrase_profile(args.content, args.content_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Phrase profile failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private repeated phrase candidates: {result['candidate_count']}; not ranked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
