"""Run pinned private knowledge validation and deterministic core evaluations."""

import argparse
import contextlib
import hashlib
import io
import json
import os
import sqlite3
import stat
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam import m4_core_check, m4_exam_activity, m4_family
from english_exam.m4_assessment import AnswerRubric
from english_exam.m4_client_contracts import (
    CatalogAdapter,
    ClientSession,
    ItemContract,
    RevisionContract,
    StaleRevisionError,
)
from english_exam.m4_context_catalog import load_previews, preview_manifest
from english_exam.m4_context_dependencies import resolve as resolve_context_dependencies
from english_exam.m4_context_evaluation import build_packet, locked_comparison
from english_exam.m4_core_check import CONTENT_PIN, V1_PIN, V2_PIN, pinned_json
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_priority_queue_eval import PROFILE_PIN
from english_exam.m4_priority_sequential import evaluate as evaluate_sequential
from english_exam.m4_session_tools import budget, phrases
from english_exam.m4_unit_exam_evidence import (
    build_profile as build_exam_profile,
)
from english_exam.m4_unit_exam_evidence import (
    validate_profile as validate_exam_profile,
)
from english_exam.m4_unit_priority_benchmark import benchmark as benchmark_unit_priority

SENSE_PIN = m4_core_check.SENSE_PIN
STRUCTURAL_PIN = m4_core_check.STRUCTURAL_PIN
VERSION = "private-core-pipeline-v1"


def _encoded(value):
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def _digest(data):
    return hashlib.sha256(data).hexdigest()


def _write_or_reuse(base: Path, payload: bytes) -> tuple[Path, str]:
    """Reuse byte-identical versioned output or create a new private revision."""
    for revision in range(1, 1000):
        path = base if revision == 1 else base.with_name(f"{base.stem}-r{revision}{base.suffix}")
        try:
            fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            if path.read_bytes() == payload:
                os.chmod(path, 0o600)
                return path, "reused"
            continue
        with os.fdopen(fd, "wb") as stream:
            stream.write(payload)
        return path, "created"
    raise FileExistsError(f"No free versioned output name for {base.name}")


def _discover(root: Path) -> dict:
    artifacts = root / "artifacts"
    inputs = {
        "sense_evidence": (artifacts / "tatoeba-sense-evidence-r1.json", SENSE_PIN),
        "structural_evidence": (
            artifacts / "tatoeba-ranked-english-lesson-evidence-r1.json",
            STRUCTURAL_PIN,
        ),
        "content": (root / "konkeroo_m4_sense_reviewed.sqlite3", CONTENT_PIN),
        "rubric_v1": (root / "rubrics/konkeroo_m4_rubrics_private_v1.json", V1_PIN),
        "rubric_v2": (root / "rubrics/konkeroo_m4_rubrics_private_v2.json", V2_PIN),
        "unit_lexical_profile": (
            root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json",
            PROFILE_PIN,
        ),
    }
    found = {}
    for name, (path, expected) in inputs.items():
        raw = path.read_bytes()
        actual = _digest(raw)
        if actual != expected:
            raise ValueError(f"Pinned input mismatch: {name}")
        found[name] = {"sha256": actual, "size_bytes": len(raw)}
    # Validate dynamic transitive pins from the ledger/profile graph as well.
    sense = pinned_json(inputs["sense_evidence"][0], SENSE_PIN)
    ledger_path = artifacts / "oewn-affix-review-ledger-r1.json"
    ledger = pinned_json(ledger_path, sense["ledger_sha256"])
    found["lesson_ledger"] = {
        "sha256": sense["ledger_sha256"],
        "size_bytes": ledger_path.stat().st_size,
    }
    profile_path = artifacts / "tatoeba-sense-profiles-r1-draft.json"
    pinned_json(profile_path, sense["profile_sha256"])
    found["sense_profiles"] = {
        "sha256": sense["profile_sha256"],
        "size_bytes": profile_path.stat().st_size,
    }
    if not ledger.get("lesson_drafts"):
        raise ValueError("Pinned lesson ledger is empty")
    return found


def _check_bound_session(root, store, units, catalog, exams):
    from english_exam.m4_pilot import SessionConfig
    from english_exam.m4_pilot_v2 import _queue, run_session
    from english_exam.m4_scheduler import replay_state

    entries = load_previews(root / "contextual", store.snapshot_sha256, units, catalog["previews"])
    config = SessionConfig("preview-check", m4_core_check.REVIEW_PIN, m4_core_check.AUDIT_PIN, 2, 2)

    def projection():
        return (
            store.history(config.learner_id),
            store.evidence_history(config.learner_id),
            replay_state(store, config.learner_id),
            _queue(store, config, 701),
        )

    # Seed a real due item. Compare at the same instant across preview attempts.
    key = next(u.key for u in units if store.has_rubric(*u.key))
    seed = store.begin_retrieval(config.learner_id, "seed", *key)
    seed.attempt("typed", "unknown")
    seed.reveal()
    seed.complete("again", 100)
    before = projection()
    if not before[-1].due:
        raise ValueError("Missing due review")
    for commands in [
        (":preview", ":study", ":quit"),
        (":preview", ":study", "unknown", "partial", ":transfer", ":reveal", "missed"),
    ]:
        answers = iter(commands)

        def read(prompt, answers=answers):
            return "" if "base and affix" in prompt else next(answers, ":quit")

        run_session(
            store,
            SessionConfig(config.learner_id, config.review_sha256, config.audit_sha256, 0, 0),
            read=read,
            write=lambda _: None,
            clock=lambda: 701,
            previews=entries,
        )
        if projection() != before:
            raise ValueError("Preview changed scheduled learning")
    for section in ("reading", "cloze", "vocabulary"):
        answers = iter((section, ":skip"))
        run_session(
            store,
            SessionConfig(config.learner_id, config.review_sha256, config.audit_sha256, 0, 0),
            read=lambda _, answers=answers: next(answers, ":quit"),
            write=lambda _: None,
            clock=lambda: 701,
            exams=exams,
        )
    if projection() != before or len(store.exam_history(config.learner_id)) != 3:
        raise ValueError("Exam recognition persistence or isolation failed")
    choices = phrases(entries)
    if not choices or choices != catalog["phrases"]:
        raise ValueError("Missing phrase bindings")
    replies = iter((":phrase", ":skip"))
    run_session(
        store,
        SessionConfig(config.learner_id, config.review_sha256, config.audit_sha256, 0, 0),
        read=lambda _: next(replies),
        write=lambda _: None,
        clock=lambda: 701,
        phrase_items=choices,
    )
    if len(store.phrase_history(config.learner_id)) != 1 or not store.displayed_words(
        config.learner_id
    ):
        raise ValueError("Missing phrase evidence")
    family = m4_family.build(entries)
    if not family or family != catalog["family"]:
        raise ValueError("Invalid family bindings")
    for mode in (":form", ":infer"):
        answers = iter((mode, ":skip", ":skip"))
        m4_family.practice(
            family,
            store,
            config.learner_id,
            lambda _, answers=answers: next(answers),
            lambda _: None,
            lambda: 701,
        )
    if projection() != before or [
        r[1] for r in store.family_history(config.learner_id) if r[1] != "exposure"
    ] != ["form", "affix", "inference_self_report"]:
        raise ValueError("Family activity isolation failed")
    rows = store.contextual_history(config.learner_id)
    if not rows or rows[0].outcome != "partial" or sum(r.activity == "recall" for r in rows) != 1:
        raise ValueError("Preview interruption or completion mismatch")
    return {
        "exam_questions": len(exams),
        "family_forms": len(family),
        "phrases": len(choices),
        "bindings": len(entries),
        "unchanged_queue": True,
        "probes": sum(e.transfer is not None for e in entries),
    }


def _check_client_contract(store, revision):
    """Exercise the terminal-independent client contracts on the pinned store."""
    adapter = CatalogAdapter(store, revision)
    catalog = adapter.contract()
    if not catalog.units:
        raise ValueError("Client catalog is empty")
    request = adapter.request("client-check", due_limit=0, new_limit=1)
    client = adapter.start_session(request, "client-session-1", 1000)
    planned = client.contract().planned
    if len(planned) != 1:
        raise ValueError("Client session planning mismatch")
    content = client.open_item("client-event-1")
    if (
        content is None
        or content.choices_available
        != catalog.find(content.artifact_sha256, content.unit_id).choices_available
    ):
        raise ValueError("Client content availability mismatch")
    client.attempt("typed", "unknown")
    if content.choices_available:
        choices = client.choices()
        client.choose(choices[0].choice_id)
    feedback = client.reveal()
    if feedback.typed_match != "unknown":
        raise ValueError("Client typed outcome mismatch")
    assessment = client.submit("again", 1000)
    if client.submit("again", 1000) != assessment:
        raise ValueError("Client submission is not idempotent")
    try:
        client.submit("good", 1000)
    except ValueError as exc:
        if str(exc) != "Submission already fixed":
            raise
    else:
        raise ValueError("Client accepted a conflicting resubmission")
    resumed = adapter.resume_session(request, client.contract().to_dict(), 1001)
    if resumed.phase != "submitted":
        raise ValueError("Client restart state mismatch")
    interrupt_request = adapter.request("client-interrupt", due_limit=0, new_limit=1)
    interrupted = adapter.start_session(interrupt_request, "client-session-4", 1000)
    interrupted.open_item("client-event-4")
    interrupted.attempt("typed", "unknown")
    restarted = adapter.resume_session(interrupt_request, interrupted.contract().to_dict(), 1001)
    if restarted.phase != "ready" or restarted.open_item("client-event-4") is None:
        raise ValueError("Client interruption recovery mismatch")
    try:
        CatalogAdapter(
            store,
            RevisionContract(
                revision.content_sha256,
                "f" * 64,
                revision.review_sha256,
                revision.audit_sha256,
            ),
        )
    except StaleRevisionError:
        pass
    else:
        raise ValueError("Client accepted a stale catalog revision")
    legacy_unit = next((unit for unit in catalog.units if not unit.rubric_available), None)
    if legacy_unit is not None:
        legacy_request = adapter.request("client-legacy", due_limit=0, new_limit=0)
        legacy = ClientSession(
            store,
            legacy_request,
            "client-session-5",
            1000,
            planned=(
                ItemContract(
                    legacy_unit.artifact_sha256,
                    legacy_unit.unit_id,
                    "new",
                ),
            ),
        )
        legacy_content = legacy.open_item("client-event-legacy")
        if legacy_content is None or legacy_content.choices_available:
            raise ValueError("Legacy client content mismatch")
        legacy.attempt("mental")
        legacy_feedback = legacy.reveal()
        if legacy_feedback.typed_match is not None:
            raise ValueError("Legacy client recorded typed evidence")
        legacy_assessment = legacy.submit("good", 1000)
        if legacy_assessment.attempt_mode != "mental":
            raise ValueError("Legacy client assessment mismatch")
    due_request = adapter.request("client-check", due_limit=1, new_limit=0)
    early = adapter.start_session(due_request, "client-session-2", 1599).contract().planned
    due = adapter.start_session(due_request, "client-session-3", 1600).contract().planned
    if early or [(item.artifact_sha256, item.unit_id) for item in due] != [
        (content.artifact_sha256, content.unit_id)
    ]:
        raise ValueError("Client evidence did not change the next session")
    return {
        "units": len(catalog.units),
        "activity_types": list(catalog.activity_types),
        "rubric_units": sum(item.rubric_available for item in catalog.units),
        "choice_units": sum(item.choices_available for item in catalog.units),
        "session_transitions": True,
        "interruption_recovery": True,
        "stale_revision_rejected": True,
        "legacy_flow_checked": legacy_unit is not None,
    }


def run(root: Path, output_dir: Path, *, now: int, sessions: int, seeds: int) -> dict:
    """Validate inputs, run integration checks, then build or reuse evaluations."""
    context_dependencies = resolve_context_dependencies(root)
    discovered = _discover(root)
    output_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(output_dir, 0o700)
    with (
        contextlib.redirect_stdout(io.StringIO()) as stdout,
        contextlib.redirect_stderr(io.StringIO()) as stderr,
    ):
        status = m4_core_check.main(["--root", str(root), "--compare-review", "--check-context"])
    if status != 0:
        raise ValueError(f"Pinned knowledge continuity check failed: {stderr.getvalue().strip()}")
    check_lines = stdout.getvalue().splitlines()
    if len(check_lines) < 3:
        raise ValueError("Knowledge check returned an incomplete report")

    sense = pinned_json(root / "artifacts/tatoeba-sense-evidence-r1.json", SENSE_PIN)
    structural = pinned_json(
        root / "artifacts/tatoeba-ranked-english-lesson-evidence-r1.json", STRUCTURAL_PIN
    )
    ledger = pinned_json(
        root / "artifacts/oewn-affix-review-ledger-r1.json", sense["ledger_sha256"]
    )
    packet, membership = build_packet(sense, structural, ledger, per_stratum=40)
    packet_path, packet_state = _write_or_reuse(
        output_dir / "context-evaluation-blind-v1.json", _encoded(packet)
    )
    key_path, key_state = _write_or_reuse(
        output_dir / "context-evaluation-blind-v1.json.key", _encoded(membership)
    )

    sequential = evaluate_sequential(root, now, sessions, seeds)
    sequential_path, sequential_state = _write_or_reuse(
        output_dir / "sequential-shadow-v1.json", _encoded(sequential)
    )
    exam_profile = build_exam_profile(
        root / "konkeroo_m4_sense_reviewed.sqlite3",
        CONTENT_PIN,
        m4_core_check.REVIEW_PIN,
        m4_core_check.AUDIT_PIN,
    )
    with TemporaryDirectory(prefix="konkeroo-exam-profile-check-") as temp_dir:
        store = EvidenceEventStore(
            root / "konkeroo_m4_sense_reviewed.sqlite3",
            CONTENT_PIN,
            Path(temp_dir) / "disposable.db",
            root / "rubrics/konkeroo_m4_rubrics_private_v2.json",
            V2_PIN,
        )
        try:
            units = store.adaptive_catalog(m4_core_check.REVIEW_PIN, m4_core_check.AUDIT_PIN)
            eligible_keys = {item.key for item in units}
            lexical = pinned_json(
                root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json", PROFILE_PIN
            )
            exams = m4_exam_activity.build_activities(
                root / "konkeroo_m4_sense_reviewed.sqlite3", CONTENT_PIN
            )
            entries = load_previews(root / "contextual", store.snapshot_sha256, units, None)
            catalog = {
                "family": m4_family.build(entries),
                "phrases": phrases(entries),
                "exam_practice": m4_exam_activity.manifest(exams),
                **exam_profile,
                "catalog_version": "private-curriculum-v5",
                "rubric_sha256": V2_PIN,
                "previews": preview_manifest(entries),
                "unit_profile_sha256": PROFILE_PIN,
                "units": [dict(row) for row in exam_profile["units"]],
            }
            features = {(row["artifact_sha256"], row["unit_id"]): row for row in lexical["units"]}
            if set(features) != eligible_keys or len(features) != len(lexical["units"]):
                raise ValueError("Lexical coverage mismatch")
            for row in catalog["units"]:
                key = (row["artifact_sha256"], row["unit_id"])
                row["curriculum"] = {
                    **features[key],
                    "eligibility": "PRIVATE_PILOT_ONLY",
                    "assessment": "provisional_rubric" if store.has_rubric(*key) else "self_rating",
                }
            from english_exam.m4_unit_exam_evidence import curriculum_features

            curriculum_features(catalog, units, store)
            preview_check = _check_bound_session(root, store, units, catalog, exams)
            client_check = _check_client_contract(
                store,
                RevisionContract(
                    CONTENT_PIN,
                    V2_PIN,
                    m4_core_check.REVIEW_PIN,
                    m4_core_check.AUDIT_PIN,
                ),
            )
        finally:
            store.close()
    validate_exam_profile(
        exam_profile,
        CONTENT_PIN,
        m4_core_check.REVIEW_PIN,
        m4_core_check.AUDIT_PIN,
        eligible_keys,
    )
    unit_priority = benchmark_unit_priority(root)
    unit_priority_path, unit_priority_state = _write_or_reuse(
        output_dir / "unit-priority-chronological-v1.json", _encoded(unit_priority)
    )
    exam_profile_path, exam_profile_state = _write_or_reuse(
        output_dir / "unit-exam-evidence-v1.json", _encoded(exam_profile)
    )
    catalog_path, catalog_state = _write_or_reuse(
        output_dir / "private-curriculum-v5.json", _encoded(catalog)
    )
    cards = []
    for entry in entries:
        lesson = entry.lesson
        rubric = AnswerRubric(*entry.unit.key, (lesson["meaning_fa"],))
        cards.append(
            {
                "lesson": lesson,
                "followup": entry.review,
                "transfer": entry.transfer,
                "suggested_rubric": {
                    "accepted": rubric.accepted,
                    "known_incorrect": [],
                    "rubric_sha256": rubric.sha256,
                },
                "decision": None,
            }
        )
    cards.sort(
        key=lambda c: (
            bool(c["followup"]["proposed_text_changes"]),
            not bool(c["transfer"]),
            c["lesson"]["unit_id"],
        )
    )
    package = {
        "status": "ASSISTANT_DRAFT_NOT_DECISIONS",
        "snapshot_sha256": CONTENT_PIN,
        "resources": catalog["previews"]["resources"],
        "phrases": catalog["phrases"],
        "cards": cards,
        "instructions": "Review original examples, sense, translations and aliases together. Hold proposed edits until a new bank revision. Record approved items separately using context-practice-decisions-v1.",
    }
    package_path, _ = _write_or_reuse(
        output_dir / "context-owner-review-v1.json", _encoded(package)
    )
    types = {u.key: u.unit_type for u in units}
    simulations = []
    for backlog in (0, 5, 20):
        plan = [
            (*u.key, "Review" if i < backlog else "New")
            for i, u in enumerate(units[: backlog + 10])
        ]
        for seconds in (180, 600, 1200):
            selected, left = budget(plan, seconds, types)
            simulations.append(
                {
                    "seconds": seconds,
                    "backlog": backlog,
                    "baseline_items": len(plan),
                    "planned": len(selected),
                    "estimated_seconds": seconds - left,
                    "due_deferred": max(0, backlog - len(selected)),
                }
            )
    review_dir = root / "evaluation/core-mission-r1"
    comparison = (
        locked_comparison(review_dir, packet, membership)
        if (review_dir / "assistant-review-lock-v1.sha256").exists()
        else None
    )
    report = {
        "context_comparison": comparison,
        "budget_simulations": simulations,
        "owner_review": {
            "path": package_path.name,
            "cards": len(cards),
            "sha256": _digest(package_path.read_bytes()),
        },
        "preview_check": preview_check,
        "client_contract_check": client_check,
        "context_dependencies": context_dependencies,
        "version": VERSION,
        "status": "PRIVATE_CHECKPOINT_PASSED",
        "inputs": discovered,
        "knowledge_check": {
            "status": "passed",
            "stdout_sha256": _digest("\n".join(check_lines).encode()),
            "line_count": len(check_lines),
            "counts": json.loads(check_lines[1]),
        },
        "outputs": {
            "curriculum": {
                "path": catalog_path.name,
                "state": catalog_state,
                "sha256": _digest(catalog_path.read_bytes()),
                "eligible_units": len(eligible_keys),
            },
            "blind_context_packet": {
                "path": packet_path.name,
                "sha256": _digest(packet_path.read_bytes()),
                "rows": len(packet["rows"]),
                "state": packet_state,
            },
            "blind_context_membership_key": {
                "path": key_path.name,
                "sha256": _digest(key_path.read_bytes()),
                "rows": len(membership["rows"]),
                "state": key_state,
            },
            "sequential_shadow": {
                "path": sequential_path.name,
                "sha256": _digest(sequential_path.read_bytes()),
                "paired_runs": len(sequential["pairs"]),
                "state": sequential_state,
            },
            "unit_exam_evidence": {
                "path": exam_profile_path.name,
                "sha256": _digest(exam_profile_path.read_bytes()),
                "eligible_units": exam_profile["eligible_units"],
                "units_with_source_questions": exam_profile["units_with_source_questions"],
                "source_question_links": exam_profile["source_question_links"],
                "state": exam_profile_state,
            },
            "unit_priority_chronological": {
                "path": unit_priority_path.name,
                "sha256": _digest(unit_priority_path.read_bytes()),
                "heldout_years": len(unit_priority["years"]),
                "state": unit_priority_state,
            },
        },
        "output_permissions": {
            "directory_mode": stat.S_IMODE(output_dir.stat().st_mode),
            "files_mode": "0600",
        },
        "limits": [
            "Assistant labels cannot approve lessons. Estimates assume representative sampling within each stratum.",
            "Scheduler replay uses fixed synthetic feedback, not learner outcomes.",
            "The command validates and evaluates pinned inputs; it does not regenerate source-derived knowledge artifacts.",
            "Missing rebuildable contextual inputs are restored byte-identically from pinned sources; authored sidecars fail closed.",
        ],
    }
    report_path, report_state = _write_or_reuse(
        output_dir / "core-pipeline-run-v1.json", _encoded(report)
    )
    return {"report": report_path.name, "report_state": report_state, **report}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "konkeroo-private")
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.home() / "konkeroo-private/evaluation/core-pipeline",
    )
    parser.add_argument("--now", type=int, default=1797840000)
    parser.add_argument("--sessions", type=int, default=30)
    parser.add_argument("--seeds", type=int, default=100)
    args = parser.parse_args(argv)
    try:
        result = run(
            args.root, args.output_dir, now=args.now, sessions=args.sessions, seeds=args.seeds
        )
    except (OSError, ValueError, TypeError, KeyError, sqlite3.Error) as exc:
        sys.stderr.write(
            f"Private core pipeline failed ({type(exc).__name__}). Check local pins.\n"
        )
        return 1
    print(
        json.dumps(
            {"report": result["report"], "status": result["status"], "outputs": result["outputs"]},
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
