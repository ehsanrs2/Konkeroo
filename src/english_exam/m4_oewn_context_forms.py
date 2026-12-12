"""Private contextual lookup candidates; never assign a Sense or learner mastery."""

import argparse
import hashlib
import json
import re
import sqlite3
import sys
from collections import Counter, defaultdict
from contextlib import closing
from pathlib import Path

from english_exam.m4_nonkid_import import write_private

VERSION = "oewn-context-form-candidates-v1"
PACKET_PIN = "4e4d4e03cc4e91c2391c0389a88be306ad891759a102644e6df3e793f36aba1b"
OEWN_PIN = "59f64b60ab79caa0febfbf723198d0f6bc52d1f3deffbb86c9cfed83b1be4606"
TOKEN = re.compile(r"[A-Za-z]+(?:['’-][A-Za-z]+)*")
POSSESSIVES = {"my", "your", "his", "her", "its", "our", "their", "one's"}


def key(text: str) -> str:
    return text.casefold().replace("’", "'")


def regular_candidates(word: str) -> list[tuple[str, str, str]]:
    """Propose dictionary-checked reversals, not a contextual lemmatizer."""
    if re.fullmatch(r"[a-z]{3,}", word) is None:
        return []
    rows = set()

    def add(base, pos, rule):
        if len(base) >= 2 and base != word:
            rows.add((base, pos, rule))

    for ending in ("ed", "ing"):
        if not word.endswith(ending):
            continue
        stem = word[: -len(ending)]
        add(stem, "verb", ending + "_remove")
        add(stem + "e", "verb", ending + "_restore_e")
        if len(stem) >= 3 and stem[-1] == stem[-2] and stem[-1] not in "aeiou":
            add(stem[:-1], "verb", ending + "_undouble")
    if word.endswith("ied"):
        add(word[:-3] + "y", "verb", "ied_to_y")
    if word.endswith("ying"):
        add(word[:-4] + "ie", "verb", "ying_to_ie")
    for pos in ("noun", "verb"):
        if word.endswith("s") and not word.endswith("ss"):
            add(word[:-1], pos, "s_remove")
        if word.endswith("es"):
            add(word[:-2], pos, "es_remove")
        if word.endswith("ies"):
            add(word[:-3] + "y", pos, "ies_to_y")
    return sorted(rows)


class Lookup:
    def __init__(self, con: sqlite3.Connection):
        self.con = con
        self.forms = defaultdict(list)
        for entry, form in con.execute(
            "SELECT entry_id, form FROM lexical_form ORDER BY entry_id, ordinal"
        ):
            self.forms[key(form)].append((entry, form))

    def entries(self, term: str, pos: str | None = None) -> list[tuple]:
        return self.con.execute(
            """
            SELECT e.entry_id, e.lemma, e.normalized_pos, e.source_pos
            FROM lemma l JOIN lexical_entry e ON e.lemma=l.lemma
            WHERE l.lookup_key=? AND (? IS NULL OR e.normalized_pos=?)
            ORDER BY e.entry_id
            """,
            (term.casefold(), pos, pos),
        ).fetchall()

    def detail(self, entry_id: str) -> dict:
        lemma, pos, source_pos = self.con.execute(
            "SELECT lemma, normalized_pos, source_pos FROM lexical_entry WHERE entry_id=?",
            (entry_id,),
        ).fetchone()
        senses = []
        for sense, synset, raw in self.con.execute(
            """
            SELECT s.sense_id, s.synset_id, y.raw_json FROM sense s
            JOIN synset y USING (synset_id)
            WHERE s.entry_id=? ORDER BY s.sense_id
            """,
            (entry_id,),
        ):
            senses.append(
                {
                    "sense_id": sense,
                    "synset_id": synset,
                    "definitions": json.loads(raw)["definition"],
                }
            )
        return {
            "entry_id": entry_id,
            "lemma": lemma,
            "normalized_pos": pos,
            "source_pos": source_pos,
            "senses": senses,
        }

    def candidates(self, word: str) -> list[dict]:
        reasons = defaultdict(list)
        for entry, lemma, _, _ in self.entries(word):
            reasons[entry].append(
                {"kind": "DIRECT", "exact_spelling": lemma == word}
            )
        for entry, form in self.forms[key(word)]:
            reasons[entry].append(
                {"kind": "OEWN_FORM", "source_form": form, "exact_spelling": form == word}
            )
        for base, pos, rule in regular_candidates(key(word)):
            for entry, _, _, _ in self.entries(base, pos):
                reasons[entry].append(
                    {"kind": "REGULAR_HYPOTHESIS", "base": base, "rule": rule}
                )
        return [
            {**self.detail(entry), "evidence": reasons[entry]}
            for entry in sorted(reasons)
        ]


def phrase_windows(excerpt: str, offset: int) -> list[tuple[int, int, str]]:
    """Enumerate 2–5 token windows containing the target, without punctuation crossing."""
    matches = list(TOKEN.finditer(excerpt))
    target = next((i for i, match in enumerate(matches) if match.start() == offset), None)
    if target is None:
        raise ValueError("Invalid target offset")
    windows = []
    for left in range(max(0, target - 4), target + 1):
        for right in range(target + 1, min(len(matches), left + 5) + 1):
            if right - left < 2:
                continue
            if any(
                not excerpt[a.end() : b.start()].isspace()
                for a, b in zip(matches[left:right], matches[left + 1 : right], strict=False)
            ):
                continue
            start, end = matches[left].start(), matches[right - 1].end()
            windows.append((start, end, " ".join(key(m.group()) for m in matches[left:right])))
    return windows


def phrase_keys(phrase: str) -> list[tuple[str, str]]:
    """Small explicit pattern inventory; no claim that a phrase has a dictionary entry."""
    words = phrase.split()
    result = [(phrase, "EXACT_WINDOW")]
    if len(words) == 2:
        if words[0] in {"make", "makes", "made", "making"} and words[1] == "sure":
            result.append(("make sure", "TEMPLATE"))
        if words[0] in {"take", "takes", "took", "taken", "taking"} and words[1] == "place":
            result.append(("take place", "TEMPLATE"))
    if (
        len(words) == 3
        and words[0] in {"make", "makes", "made", "making"}
        and words[1] in POSSESSIVES
        and words[2] == "way"
    ):
        result.append(("make one's way", "TEMPLATE"))
    return result


def context_candidates(lookup: Lookup, context: dict, word: str) -> dict:
    excerpt = context["excerpt"]
    offset = context["target_offset_in_excerpt"]
    target = TOKEN.match(excerpt, offset)
    if target is None or key(target.group()) != key(word):
        raise ValueError("Context target does not match packet word")
    phrases = []
    for start, end, phrase in phrase_windows(excerpt, offset):
        for term, kind in phrase_keys(phrase):
            entries = lookup.entries(term)
            if entries or kind == "TEMPLATE":
                phrases.append(
                    {
                        "start": start,
                        "end": end,
                        "surface": excerpt[start:end],
                        "lookup": term,
                        "evidence": kind,
                        "entries": [lookup.detail(entry[0]) for entry in entries],
                        "selected_sense_id": None,
                    }
                )
    return {
        "source_ref": context["source_ref"],
        "excerpt_sha256": hashlib.sha256(excerpt.encode("utf-8")).hexdigest(),
        "target_offset_in_excerpt": offset,
        "target_surface": target.group(),
        "phrases": phrases,
        "selected_sense_id": None,
    }


def build(con: sqlite3.Connection, packets: dict) -> dict:
    if packets["version"] != "lexical-review-packets-r1":
        raise ValueError("Unexpected packet schema")
    lookup = Lookup(con)
    rows = []
    counts = Counter()
    seen = set()
    for packet in packets["review_packets"]:
        word = packet["evidence"]["word"]
        if word in seen:
            raise ValueError("Repeated packet word")
        seen.add(word)
        entries = lookup.candidates(word)
        contexts = [
            context_candidates(lookup, context, word)
            for role in sorted(packet["exam_contexts"])
            for context in packet["exam_contexts"][role]
        ]
        for kind in ("DIRECT", "OEWN_FORM", "REGULAR_HYPOTHESIS"):
            counts[kind + "_rows"] += any(
                item["kind"] == kind for entry in entries for item in entry["evidence"]
            )
        counts["contexts"] += len(contexts)
        counts["contexts_with_phrase_candidates"] += sum(bool(c["phrases"]) for c in contexts)
        counts["contexts_with_template_candidates"] += sum(
            any(p["evidence"] == "TEMPLATE" for p in c["phrases"]) for c in contexts
        )
        rows.append(
            {
                "word": word,
                "entries": entries,
                "contexts": contexts,
                "selected_sense_id": None,
                "status": "UNREVIEWED_CANDIDATES",
            }
        )
    return {
        "version": VERSION,
        "status": "UNREVIEWED_PRIVATE_CANDIDATES",
        "rights_status": "UNVERIFIED",
        "source_sha256s": {"packets": PACKET_PIN, "oewn": OEWN_PIN},
        "counts": {"packets": len(rows), **dict(sorted(counts.items()))},
        "rows": rows,
    }


def digest(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def checkpointed(path: Path) -> None:
    if any(Path(str(path) + suffix).exists() for suffix in ("-wal", "-shm", "-journal")):
        raise ValueError("Expected checkpointed database")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--packets", type=Path, required=True)
    parser.add_argument("--oewn", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        db = args.oewn.resolve(strict=True)
        checkpointed(db)
        raw = args.packets.read_bytes()
        if hashlib.sha256(raw).hexdigest() != PACKET_PIN or digest(db) != OEWN_PIN:
            raise ValueError("Input digest mismatch")
        packets = json.loads(raw)
        if packets["source_sha256s"]["oewn"] != OEWN_PIN:
            raise ValueError("Packet source mismatch")
        with closing(sqlite3.connect(db.as_uri() + "?mode=ro&immutable=1", uri=True)) as con:
            con.execute("PRAGMA query_only=ON")
            result = build(con, packets)
        checkpointed(db)
        if digest(db) != OEWN_PIN or digest(args.packets) != PACKET_PIN:
            raise ValueError("Input changed during lookup")
        if result["counts"]["packets"] != 12 or result["counts"]["contexts"] != 59:
            raise ValueError("Unexpected pinned packet counts")
        write_private(args.output, result)
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Context form lookup failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(json.dumps(result["counts"], sort_keys=True))
    print("OEWN_CONTEXT_FORM_CANDIDATES_R1_COMPLETE")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
