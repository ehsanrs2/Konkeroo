"""Disposable synthetic MVP workspace for private owner usability checks."""

import argparse
import hashlib
import json
import sqlite3
import sys
from contextlib import closing
from datetime import UTC, datetime
from pathlib import Path

from english_exam import m4_gallery, m4_pilot_v2, m4_xp_preview
from english_exam.m4_assessment import AnswerRubric, Choice
from english_exam.m4_demo_preferences import read_show_xp, save_show_xp
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_rubrics import CATALOG_VERSION

VERSION = "synthetic-usability-v1"
LEARNER = "synthetic-demo"
ARTIFACT = "a" * 64
KNOWLEDGE = "b" * 64
REVIEW = "c" * 64
AUDIT = "d" * 64
MARKER = "demo-workspace.json"

# Original teaching examples, not sourced from exam booklets.
_WORDS = (
    ("reliable", "قابل اعتماد", "Reliable means dependable.", 5),
    ("concise", "مختصر", "Concise means brief and clear.", 4),
    ("cautious", "محتاط", "Cautious means careful to avoid risk.", 3),
    ("abundant", "فراوان", "Abundant means plentiful.", 2),
    ("reluctant", "بی میل", "Reluctant means unwilling or hesitant.", 1),
    ("blocked", "نمونه", "Intentionally ineligible demonstration.", 10),
)
_SCHEMA = """
CREATE TABLE learning_unit (
    artifact_sha256 TEXT, unit_id TEXT, knowledge_sha256 TEXT,
    concept_id TEXT, unit_type TEXT, prompt TEXT, review_eligibility TEXT,
    PRIMARY KEY (artifact_sha256, unit_id)
);
CREATE VIEW learning_unit_prompt AS SELECT * FROM learning_unit;
CREATE TABLE learning_unit_feedback (
    artifact_sha256 TEXT, unit_id TEXT, expected_answer TEXT, feedback_fa TEXT,
    grading_guidance_fa TEXT, caveats_json TEXT,
    PRIMARY KEY (artifact_sha256, unit_id)
);
CREATE TABLE question_concept (artifact_sha256 TEXT, concept_id TEXT, question_id TEXT);
CREATE TABLE concept_cluster_member (
    audit_sha256 TEXT, cluster_id TEXT, knowledge_sha256 TEXT, concept_id TEXT
);
CREATE TABLE sense_review_mapping (
    review_sha256 TEXT, prior_audit_sha256 TEXT, prior_cluster_id TEXT, cluster_id TEXT
);
CREATE TABLE sense_review_cluster (
    review_sha256 TEXT, cluster_id TEXT, kind TEXT, source_anchored_question_count INT
);
"""


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _prompt(word: str) -> str:
    return f"Synthetic practice: give the Persian meaning of {word}."


def _write_json(path: Path, value: object) -> None:
    with path.open("x", encoding="utf-8") as output:
        json.dump(value, output, ensure_ascii=False, indent=2)


def _build_content(root: Path) -> dict[str, str]:
    content = root / "content.db"
    with closing(sqlite3.connect(content)) as con, con:
        con.executescript(_SCHEMA)
        for word, answer, explanation, count in _WORDS:
            gate = "REVIEW_REQUIRED" if word == "blocked" else "PRIVATE_PILOT_ONLY"
            con.execute(
                "INSERT INTO learning_unit VALUES (?, ?, ?, ?, 'MEANING_RECALL', ?, ?)",
                (ARTIFACT, word, KNOWLEDGE, word, _prompt(word), gate),
            )
            con.execute(
                "INSERT INTO learning_unit_feedback VALUES (?, ?, ?, ?, ?, ?)",
                (
                    ARTIFACT,
                    word,
                    answer,
                    explanation,
                    "Rate your initial recall, not assisted recognition.",
                    "[]",
                ),
            )
            con.execute(
                "INSERT INTO question_concept VALUES (?, ?, ?)",
                (KNOWLEDGE, word, f"synthetic-{word}"),
            )
            con.execute(
                "INSERT INTO sense_review_cluster VALUES (?, ?, 'vocabulary', ?)",
                (REVIEW, word, count),
            )
            con.execute(
                "INSERT INTO sense_review_mapping VALUES (?, ?, ?, ?)",
                (REVIEW, AUDIT, word, word),
            )
            con.execute(
                "INSERT INTO concept_cluster_member VALUES (?, ?, ?, ?)",
                (AUDIT, word, KNOWLEDGE, word),
            )
    snapshot = _digest(content)
    records = []
    # Two rubric-backed units, one with reviewed fictional choices, one without.
    for word, answer, _, _ in _WORDS[:2]:
        choices = (
            (
                Choice("a", "محتاط"),
                Choice("b", answer),
                Choice("c", "فراوان"),
                Choice("d", "بی میل"),
            )
            if word == "reliable"
            else ()
        )
        rubric = AnswerRubric(
            ARTIFACT,
            word,
            (answer,),
            ("محتاط", "فراوان", "بی میل"),
            choices,
            "b" if choices else None,
        )
        records.append(
            {
                "artifact_sha256": ARTIFACT,
                "unit_id": word,
                "prompt_sha256": hashlib.sha256(_prompt(word).encode()).hexdigest(),
                "source_question_ids": [f"synthetic-{word}"],
                "review_note": "Original synthetic demonstration rubric; not validated.",
                "accepted": list(rubric.accepted),
                "known_incorrect": list(rubric.known_incorrect),
                "choices": [
                    {"choice_id": choice.choice_id, "text": choice.text} for choice in choices
                ],
                "correct_choice_id": rubric.correct_choice_id,
                "rubric_sha256": rubric.sha256,
            }
        )
    catalog = root / "catalog.json"
    _write_json(
        catalog,
        {
            "version": CATALOG_VERSION,
            "snapshot_sha256": snapshot,
            "review_status": "ASSISTANT_PROVISIONAL",
            "records": records,
        },
    )
    return {"version": VERSION, "content_sha256": snapshot, "catalog_sha256": _digest(catalog)}


def _load(root: Path) -> dict[str, str]:
    data = json.loads((root / MARKER).read_text(encoding="utf-8"))
    if not isinstance(data, dict) or data.get("version") != VERSION:
        raise ValueError("Not a synthetic demo workspace")
    for name in ("content", "catalog"):
        path = root / ("content.db" if name == "content" else "catalog.json")
        if _digest(path) != data.get(f"{name}_sha256"):
            raise ValueError("Synthetic input hash mismatch")
    if not (root / "learner.db").is_file() or not (root / "quests").is_dir():
        raise ValueError("Incomplete demo workspace")
    return data


def _common(root: Path, pins: dict[str, str]) -> list[str]:
    return [
        "--content",
        str(root / "content.db"),
        "--content-sha256",
        pins["content_sha256"],
        "--catalog",
        str(root / "catalog.json"),
        "--catalog-sha256",
        pins["catalog_sha256"],
        "--learner-db",
        str(root / "learner.db"),
        "--learner-id",
        LEARNER,
        "--review-sha256",
        REVIEW,
        "--audit-sha256",
        AUDIT,
    ]


def _art_args(assets_dir: Path | None) -> list[str]:
    return ["--assets-dir", str(assets_dir)] if assets_dir is not None else []


def _gallery(
    root: Path,
    pins: dict[str, str],
    output: Path,
    assets_dir: Path | None,
    *,
    goal: bool = True,
    show_xp: bool = False,
) -> int:
    args = [
        *_common(root, pins),
        "--zone",
        "0=UTC",
        "--quest-dir",
        str(root / "quests"),
        "--personal-best",
        "--output",
        str(output),
        *_art_args(assets_dir),
    ]
    if not goal:
        args.append("--no-weekly-goal")
    result = m4_gallery.main(args, demo_xp=show_xp)
    if result == 0:
        print(f"Open in your browser: {output}")
    return result


def _init(root: Path, assets_dir: Path | None) -> int:
    checkout = Path(__file__).resolve().parents[2]
    if (checkout / ".git").exists() and root.is_relative_to(checkout):
        raise ValueError("Create the demo outside the repository")
    root.mkdir(mode=0o700)  # Exclusive creation; no existing workspace is overwritten.
    (root / "quests").mkdir(mode=0o700)
    pins = _build_content(root)
    store = EvidenceEventStore(
        root / "content.db",
        pins["content_sha256"],
        root / "learner.db",
        root / "catalog.json",
        pins["catalog_sha256"],
    )
    store.close()
    if _gallery(root, pins, root / "gallery-initial.html", assets_dir):
        return 1
    for name, extra in (("with-xp.html", []), ("without-xp.html", ["--without-xp"])):
        if m4_xp_preview.main(
            ["--scenario", "3", "--output", str(root / name), *_art_args(assets_dir), *extra]
        ):
            return 1
    _write_json(root / MARKER, pins)
    print("Synthetic workspace ready. No real XP is awarded. Demo dates use UTC.")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("init", "practice", "gallery", "settings"))
    parser.add_argument("--workspace", type=Path, required=True)
    parser.add_argument("--assets-dir", type=Path)
    parser.add_argument("--without-quest", action="store_true")
    parser.add_argument("--quest-limit", type=int, choices=range(11), default=3)
    parser.add_argument("--no-weekly-goal", action="store_true")
    xp = parser.add_mutually_exclusive_group()
    xp.add_argument("--xp", dest="show_xp", action="store_true", help="Show demo progression")
    xp.add_argument("--no-xp", dest="show_xp", action="store_false", help="Hide demo progression")
    parser.set_defaults(show_xp=None)
    args = parser.parse_args(argv)
    if args.show_xp is not None and args.action not in ("gallery", "settings"):
        parser.error("--xp and --no-xp require gallery or settings")
    try:
        root = args.workspace.resolve()
        if args.action == "init":
            return _init(root, args.assets_dir)
        pins = _load(root)
        if args.action == "settings":
            if args.show_xp is not None:
                save_show_xp(root, args.show_xp)
            print("XP display: " + ("On" if read_show_xp(root) else "Off"))
            return 0
        if args.action == "practice":
            print("Synthetic practice only. This is not an exam or mastery assessment.")
            flags = [*_common(root, pins), "--due-limit", "5", "--new-limit", "2"]
            if not args.without_quest:
                flags += [
                    "--quest-dir",
                    str(root / "quests"),
                    "--zone",
                    "0=UTC",
                    "--quest-limit",
                    str(args.quest_limit),
                ]
            return m4_pilot_v2.main(flags)
        stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%S%fZ")
        return _gallery(
            root,
            pins,
            root / f"gallery-{stamp}.html",
            args.assets_dir,
            goal=not args.no_weekly_goal,
            show_xp=read_show_xp(root) if args.show_xp is None else args.show_xp,
        )
    except (OSError, ValueError, TypeError, sqlite3.Error) as exc:
        sys.stderr.write(f"Synthetic demo error ({type(exc).__name__}); check local workspace.\n")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
