"""Unscheduled recognition against a transcribed key with separate provisional feedback."""

import hashlib
import json
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

POLICY = "private-exam-agreement-v1"


@dataclass(frozen=True)
class ExamActivity:
    question_id: str
    section: str
    passage: str
    prompt: str
    options: tuple[str, ...]
    source_position: int
    explanation: str
    revision: str


def build_activities(path: Path, snapshot: str) -> tuple[ExamActivity, ...]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != snapshot:
        raise ValueError("Exam snapshot mismatch")
    with closing(sqlite3.connect(":memory:")) as db:
        db.deserialize(raw)
        db.execute("PRAGMA query_only=ON")
        rows = db.execute("""
        SELECT q.question_id,q.section,p.body,q.stem,q.cloze_blank_number,q.year,q.question_number,
            r.source_key_positions_json,a.option_position,e.explanation_fa,e.artifact_sha256,
            r.reconciliation_sha256,r.ai_run_sha256,r.source_key_sha256
        FROM exam_question q JOIN reconciliation r USING(question_id)
        JOIN educational_explanation e USING(question_id,reconciliation_sha256,ai_run_sha256)
        JOIN ai_solution a ON a.question_id=q.question_id AND a.run_sha256=r.ai_run_sha256
        LEFT JOIN exam_passage p USING(year,passage_id)
        WHERE q.content_review_status='OWNER_CONFIRMED_TRANSCRIPTION'
        AND r.comparison_status='AGREES' AND r.review_status='AGREEMENT_ONLY'
        AND e.status='PROVISIONAL_EDUCATIONAL_EXPLANATION'
        ORDER BY q.year,q.question_number
        """)
        activities = []
        seen = set()
        for row in rows:
            qid, section, passage, stem, blank, year, number, positions, answer, feedback, *pins = (
                row
            )
            choices = db.execute(
                "SELECT position,body FROM exam_option WHERE year=? AND question_number=? ORDER BY position",
                (year, number),
            ).fetchall()
            if (
                qid in seen
                or section not in ("reading", "cloze", "vocabulary")
                or not all(pins)
                or not feedback
                or not feedback.strip()
                or json.loads(positions) != [answer]
                or answer not in range(1, len(choices) + 1)
                or len(choices) < 2
                or [i for i, _ in choices] != list(range(1, len(choices) + 1))
                or any(not text or not text.strip() for _, text in choices)
                or (section in ("reading", "cloze") and not (passage or "").strip())
                or (section == "cloze" and not blank)
                or (section != "cloze" and not (stem or "").strip())
            ):
                raise ValueError("Invalid exam recognition record")
            seen.add(qid)
            revision = hashlib.sha256(
                json.dumps([POLICY, snapshot, qid, pins]).encode()
            ).hexdigest()
            prompt = f"Choose the completion for blank {blank}." if section == "cloze" else stem
            activities.append(
                ExamActivity(
                    qid,
                    section,
                    passage or "",
                    prompt,
                    tuple(text for _, text in choices),
                    answer,
                    feedback,
                    revision,
                )
            )
    if not activities:
        raise ValueError("Empty exam practice bank")
    return tuple(activities)


def manifest(activities):
    return {
        "policy": POLICY,
        "credit": "recognition_only",
        "questions": [[q.question_id, q.section, q.revision] for q in activities],
    }


def practice(activities, store, learner, read, write, clock):
    history = store.exam_history(learner)
    matches = sum(row[2] == "key_match" for row in history)
    write(
        f"Exam recognition | {len(history)} attempts, {matches} source-key matches. No scheduler credit."
    )
    section = read(
        "Optional exam practice (cloze, reading, vocabulary or Enter to finish): "
    ).strip()
    candidates = [q for q in activities if q.section == section]
    if not candidates:
        return
    last = {(qid, rev): (outcome, at) for qid, rev, outcome, at in history}
    now = clock()

    def priority(q):
        prior = last.get((q.question_id, q.revision))
        if prior is None:
            return (1, 0, q.question_id)
        outcome, at = prior
        return (0 if outcome != "key_match" and now - at >= 86400 else 2, at, q.question_id)

    q = min(candidates, key=priority)
    if priority(q)[0] == 2 and now - priority(q)[1] < 86400:
        write("No fresh or delayed questions in this section.")
        return
    from english_exam.m4_session_tools import tracked

    output = write
    write = tracked(store, learner, output, clock, "exam_" + section, q.revision)
    write(q.question_id)
    if q.passage:
        write(q.passage)
    write(q.prompt)
    for i, option in enumerate(q.options, 1):
        write(f"{i}. {option}")
    while True:
        response = read("Option number, :skip for unknown, or :quit: ").strip()
        if response == ":quit":
            return
        if response == ":skip":
            outcome = "unknown"
            break
        if response in {str(i) for i in range(1, len(q.options) + 1)}:
            outcome = "key_match" if int(response) == q.source_position else "key_mismatch"
            break
    store.record_exam(learner, q.question_id, q.revision, outcome, clock())
    write(f"{outcome} | Transcribed key {q.source_position}. AI agrees. Final answer unverified.")
    write("Provisional explanation")
    tracked(store, learner, output, clock, "exam_feedback", q.revision)(q.explanation)
