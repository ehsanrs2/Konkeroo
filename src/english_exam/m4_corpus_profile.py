"""Private descriptive surface-token profile of the pinned exam transcription."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from pathlib import Path

VERSION = "exam-surface-profile-v1"
TOKEN = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")
SECTIONS = ("vocabulary", "cloze", "reading")


def tokens(text: str) -> list[str]:
    """Keep contractions and hyphenated forms; no stemming or semantic merging."""
    return TOKEN.findall(text.replace("’", "'").lower())


def profile(content: Path, expected_sha256: str) -> dict:
    content = content.resolve(strict=True)
    if any(Path(str(content) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Expected checkpointed content")
    blob = content.read_bytes()
    if hashlib.sha256(blob).hexdigest() != expected_sha256:
        raise ValueError("Content digest mismatch")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(blob)
        con.execute("PRAGMA query_only=ON")
        if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Invalid content integrity")
        if con.execute("PRAGMA foreign_key_check").fetchone() is not None:
            raise ValueError("Invalid content references")
        questions = con.execute(
            "SELECT year, question_number, section, stem, passage_id, content_review_status "
            "FROM exam_question ORDER BY year, question_number"
        ).fetchall()
        options = con.execute(
            "SELECT year, question_number, position, body FROM exam_option "
            "ORDER BY year, question_number, position"
        ).fetchall()
        passages = con.execute(
            "SELECT year, passage_id, kind, body FROM exam_passage ORDER BY year, passage_id"
        ).fetchall()
    finally:
        con.close()
    if not questions:
        raise ValueError("Empty corpus")
    qmap = {(y, q): (section, stem, p, status) for y, q, section, stem, p, status in questions}
    pmap = {(y, p): (kind, body) for y, p, kind, body in passages}
    if len(qmap) != len(questions) or len(pmap) != len(passages):
        raise ValueError("Duplicate source identity")
    positions = defaultdict(list)
    counts = defaultdict(Counter)
    years = defaultdict(Counter)
    roles = Counter()
    documents = Counter()
    year_totals = Counter()
    direct_questions = defaultdict(set)
    passage_counts = Counter()
    doc_counts = Counter()

    def add(year, section, role, text, question=None):
        if section not in SECTIONS or not isinstance(text, str) or not text.strip():
            raise ValueError("Invalid source text")
        key = f"{section}:{role}"
        words = Counter(tokens(text))
        total = sum(words.values())
        roles[key] += total
        documents[key] += 1
        year_totals[year] += total
        for word, count in words.items():
            counts[word][key] += count
            years[word][year] += count
            doc_counts[word] += 1
            if question is not None:
                direct_questions[word].add((year, question))
            if role == "passage":
                passage_counts[word] += 1

    for y, q, section, stem, p, status in questions:
        if section not in SECTIONS or status != "OWNER_CONFIRMED_TRANSCRIPTION":
            raise ValueError("Expected reviewed source transcription")
        if section == "vocabulary":
            if p is not None:
                raise ValueError("Unexpected passage link")
        elif (y, p) not in pmap or pmap[y, p][0] != section:
            raise ValueError("Invalid passage link")
        if section == "cloze":
            if stem is not None:
                raise ValueError("Unexpected cloze stem")
        else:
            add(y, section, "stem", stem, q)
    for y, q, position, body in options:
        if (y, q) not in qmap:
            raise ValueError("Orphan option")
        positions[y, q].append(position)
        add(y, qmap[y, q][0], "option", body, q)
    if any(positions[key] != [1, 2, 3, 4] for key in qmap):
        raise ValueError("Expected four options per question")
    linked = {(y, p) for y, _, _, _, p, _ in questions if p is not None}
    if linked != set(pmap):
        raise ValueError("Unlinked passage")
    for y, p, kind, body in passages:
        add(y, kind, "passage", body)
    rows = [
        {
            "token": word,
            "count": sum(counts[word].values()),
            "role_counts": dict(sorted(counts[word].items())),
            "year_counts": dict(sorted(years[word].items())),
            "year_range": len(years[word]),
            "document_range": doc_counts[word],
            "direct_question_range": len(direct_questions[word]),
            "passage_range": passage_counts[word],
        }
        for word in sorted(counts)
    ]
    return {
        "version": VERSION,
        "snapshot_sha256": expected_sha256,
        "questions": len(questions),
        "options": len(options),
        "passages": len(passages),
        "token_count": sum(roles.values()),
        "type_count": len(rows),
        "role_totals": dict(sorted(roles.items())),
        "role_documents": dict(sorted(documents.items())),
        "year_totals": dict(sorted(year_totals.items())),
        "tokens": rows,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content", type=Path, required=True)
    parser.add_argument("--content-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = profile(args.content, args.content_sha256)
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as output:
            output.write(data)
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Corpus profile failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private profile: {result['token_count']} tokens, {result['type_count']} types.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
