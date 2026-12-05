"""Validate private provisional context lessons against exact eligible revisions."""

import argparse
import hashlib
import json
import os
import re
import sqlite3
import sys
from pathlib import Path

VERSION = "context-lesson-bank-v1"
TOKEN = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")


def _read(path, pin):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != pin:
        raise ValueError("Input digest mismatch")
    return data


def _object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def _load(path, pin):
    return json.loads(_read(path, pin), object_pairs_hook=_object)


def _span(sentence, target):
    matches = [m for m in TOKEN.finditer(sentence) if m.group().lower() == target]
    if len(matches) != 1 or len(TOKEN.findall(sentence)) < 4 or sentence[-1:] not in ".?!":
        raise ValueError("Expected one target in a complete example")
    return [matches[0].start(), matches[0].end()]


def _index(rows, fields):
    result = {}
    for row in rows:
        key = tuple(row[field] for field in fields)
        if key in result:
            raise ValueError("Duplicate input identity")
        result[key] = row
    return result


def _source(con, unit, lesson):
    rows = con.execute(
        """
        SELECT qc.source_kind, qc.source_ref, qc.source_start, qc.source_end,
               qc.source_excerpt, q.year, q.question_number, q.stem
        FROM question_concept qc JOIN exam_question q USING (question_id)
        WHERE qc.artifact_sha256=? AND qc.concept_id=? AND qc.question_id=?
          AND qc.source_ref=? AND qc.derivation='SOURCE_ANCHORED_CONCEPT'
          AND q.content_review_status='OWNER_CONFIRMED_TRANSCRIPTION'
        """,
        (*unit, lesson["source_question_id"], lesson["source_ref"]),
    ).fetchall()
    if len(rows) != 1:
        raise ValueError("Missing or ambiguous source link")
    kind, ref, start, end, excerpt, year, question, stem = rows[0]
    if kind == "stem" and ref == lesson["source_question_id"]:
        body = stem
    elif kind == "option" and ref.rsplit(":", 1)[0] == lesson["source_question_id"]:
        options = con.execute(
            "SELECT body FROM exam_option WHERE year=? AND question_number=? AND position=?",
            (year, question, int(ref.rsplit(":", 1)[1])),
        ).fetchall()
        if len(options) != 1:
            raise ValueError("Missing source option")
        body = options[0][0]
    else:
        raise ValueError("Unsupported source link")
    if (
        not isinstance(body, str)
        or not 0 <= start < end <= len(body)
        or body[start:end] != excerpt
        or excerpt.lower() != lesson["target"]
    ):
        raise ValueError("Source span mismatch")
    return {"kind": kind, "start": start, "end": end}


def bank(
    content: Path,
    pin: str,
    unit_path: Path,
    unit_pin: str,
    affix_path: Path,
    affix_pin: str,
    review_path: Path,
    review_pin: str,
) -> dict:
    units = _load(unit_path, unit_pin)
    affixes = _load(affix_path, affix_pin)
    review = _load(review_path, review_pin)
    if (
        units["version"] != "unit-lexical-candidates-v1"
        or affixes["version"] != "affix-candidates-v1"
        or review["version"] != "context-lesson-review-v1"
        or review["status"] != "ASSISTANT_PROVISIONAL"
        or any(obj["snapshot_sha256"] != pin for obj in (units, affixes, review))
        or units["lexical_profile_sha256"] != affixes["profile_sha256"]
        or review["unit_profile_sha256"] != unit_pin
        or review["affix_profile_sha256"] != affix_pin
    ):
        raise ValueError("Incompatible lesson inputs")
    keys = ("artifact_sha256", "unit_id")
    by_unit = _index(units["units"], keys)
    selected = _index(review["lessons"], keys)
    patterns = _index(affixes["patterns"], ("id",))
    if not selected or len(by_unit) != units["eligible_units"]:
        raise ValueError("Invalid unit or lesson coverage")
    con = sqlite3.connect(":memory:")
    try:
        con.deserialize(_read(content, pin))
        con.execute("PRAGMA query_only=ON")
        if con.execute("PRAGMA integrity_check").fetchall() != [("ok",)]:
            raise ValueError("Content integrity failure")
        if con.execute("PRAGMA foreign_key_check").fetchall():
            raise ValueError("Content foreign key failure")
        eligible = con.execute(
            "SELECT artifact_sha256, unit_id FROM learning_unit_prompt "
            "WHERE review_eligibility='PRIVATE_PILOT_ONLY'"
        ).fetchall()
        if len(eligible) != len(by_unit) or set(eligible) != set(by_unit):
            raise ValueError("Eligible identity mismatch")
        lessons = []
        for key, lesson in sorted(selected.items()):
            meta = by_unit.get(key)
            if (
                meta is None
                or meta["status"] != "exact_label_candidate"
                or meta["surface_features"]["token"] != lesson["target"]
                or meta["cluster_id"] != lesson["cluster_id"]
                or meta["prompt_sha256"] != lesson["prompt_sha256"]
                or lesson["origin"] != "AUTHORED_PROVISIONAL"
            ):
                raise ValueError("Unmatched lesson identity")
            actual = con.execute(
                """
                SELECT p.prompt, p.knowledge_sha256, p.concept_id, c.label_en,
                       c.meaning_fa, s.cluster_id
                FROM learning_unit_prompt p JOIN learning_unit u USING (artifact_sha256, unit_id)
                JOIN language_concept c ON c.artifact_sha256=p.knowledge_sha256
                    AND c.concept_id=p.concept_id
                JOIN concept_cluster_member m ON m.knowledge_sha256=u.knowledge_sha256
                    AND m.concept_id=u.concept_id
                JOIN sense_review_mapping s ON s.prior_audit_sha256=m.audit_sha256
                    AND s.prior_cluster_id=m.cluster_id
                WHERE p.artifact_sha256=? AND p.unit_id=?
                  AND p.review_eligibility='PRIVATE_PILOT_ONLY'
                  AND u.review_eligibility='PRIVATE_PILOT_ONLY'
                  AND p.unit_type='MEANING_RECALL' AND u.unit_type='MEANING_RECALL'
                  AND c.kind='vocabulary' AND s.review_sha256=? AND m.audit_sha256=?
                """,
                (*key, units["review_sha256"], units["audit_sha256"]),
            ).fetchall()
            if len(actual) != 1:
                raise ValueError("Invalid eligible mapping")
            prompt, knowledge, concept, label, meaning, cluster = actual[0]
            if (
                hashlib.sha256(prompt.encode()).hexdigest() != lesson["prompt_sha256"]
                or label.lower() != lesson["target"]
                or meaning != lesson["meaning_fa"]
                or cluster != lesson["cluster_id"]
            ):
                raise ValueError("Lesson metadata mismatch")
            for field in ("meaning_fa", "study_fa", "practice_fa"):
                if not isinstance(lesson[field], str) or not lesson[field].strip():
                    raise ValueError("Missing Persian teaching content")
            if lesson["pos"] not in ("Noun", "Verb", "Adjective", "Adverb"):
                raise ValueError("Invalid proposed POS")
            if " ".join(lesson["study"].lower().split()) == " ".join(
                lesson["practice"].lower().split()
            ):
                raise ValueError("Repeated example")
            morphology = None
            pattern_id = lesson["affix_pattern"]
            if lesson["morphology_status"] == "reviewed_step":
                pattern = patterns[(pattern_id,)]
                members = _index(pattern["members"], ("form",))
                member = members[(lesson["target"],)]
                morphology = {
                    **{
                        k: pattern[k]
                        for k in ("id", "position", "affix", "meaning_en", "meaning_fa")
                    },
                    **member,
                }
            elif lesson["morphology_status"] != "unresolved" or pattern_id is not None:
                raise ValueError("Invalid morphology status")
            lessons.append(
                {
                    **lesson,
                    "source_span": _source(con, (knowledge, concept), lesson),
                    "study_span": _span(lesson["study"], lesson["target"]),
                    "practice_span": _span(lesson["practice"], lesson["target"]),
                    "morphology": morphology,
                }
            )
    finally:
        con.close()
    return {
        "version": VERSION,
        "status": "ASSISTANT_PROVISIONAL",
        "snapshot_sha256": pin,
        "unit_profile_sha256": unit_pin,
        "affix_profile_sha256": affix_pin,
        "review_sha256": review_pin,
        "eligible_units": len(by_unit),
        "lesson_count": len(lessons),
        "distinct_targets": len({lesson["target"] for lesson in lessons}),
        "morphology_count": sum(lesson["morphology"] is not None for lesson in lessons),
        "lessons": lessons,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("content", "unit-profile", "affix-profile", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        result = bank(
            args.content,
            args.content_sha256,
            args.unit_profile,
            args.unit_profile_sha256,
            args.affix_profile,
            args.affix_profile_sha256,
            args.review,
            args.review_sha256,
        )
        data = json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(f"Context bank failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private provisional context lessons: {result['lesson_count']}; no runtime change.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
