import json
import os
from dataclasses import replace
from datetime import UTC, datetime

import pytest
import test_m4_pilot_v2

from english_exam.m4_achievements import AwardScope, DayPolicy, ZoneChange, evaluate_participation
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_gallery import render_gallery
from english_exam.m4_quest_plans import retained_daily_plan
from english_exam.m4_quests import evaluate_from_store
from english_exam.m4_scheduler import replay_state

files = test_m4_pilot_v2.files
A, R, C = test_m4_pilot_v2.A, test_m4_pilot_v2.R, test_m4_pilot_v2.C
POLICY = DayPolicy((ZoneChange(0, "UTC"),))
NOW = int(datetime(2026, 11, 23, 12, tzinfo=UTC).timestamp())
LEARNER = "private-quest-learner"
EVENT = "private-quest-event"


def _directory(tmp_path):
    directory = tmp_path / "plans"
    directory.mkdir(mode=0o700)
    return directory


def _scope(store):
    return AwardScope(LEARNER, store.snapshot_sha256, R, C)


def _plan(store, directory, *, now=NOW, limit=2, policy=POLICY, scope=None):
    return retained_daily_plan(
        store, scope or _scope(store), policy, now, directory, start_limit=limit
    )


def _commit(store, unit="a", at=NOW, event_id=EVENT):
    session = store.begin(LEARNER, event_id, A, unit)
    session.record_attempt()
    session.reveal()
    session.complete("again", at)


def test_restart_keeps_exact_plan_and_original_limit(files, tmp_path):
    directory = _directory(tmp_path)
    instance = EvidenceEventStore(*files)
    try:
        assert _plan(instance, directory, limit=None) is None
        assert list(directory.iterdir()) == []
        daily = _plan(instance, directory)
        path = next(directory.iterdir())
        original = path.read_bytes()
        _commit(instance)
    finally:
        instance.close()
    instance = EvidenceEventStore(*files)
    try:
        before = instance.history(LEARNER), replay_state(instance, LEARNER)
        resumed = _plan(instance, directory, now=NOW + 1, limit=10)
        assert resumed == daily
        assert evaluate_from_store(instance, resumed, NOW + 1).completed == 1
        assert (instance.history(LEARNER), replay_state(instance, LEARNER)) == before
        assert path.read_bytes() == original
        if os.name == "posix":
            assert path.stat().st_mode & 0o777 == 0o600
        assert LEARNER not in path.name
    finally:
        instance.close()


def test_next_date_and_learner_scope_are_separate(files, tmp_path):
    directory = _directory(tmp_path)
    instance = EvidenceEventStore(*files)
    try:
        first = _plan(instance, directory)
        assert _plan(instance, directory, now=NOW + 43200, limit=None) is None
        second = _plan(instance, directory, now=NOW + 43200)
        assert second.local_date != first.local_date
        other = _plan(instance, directory, scope=replace(_scope(instance), learner_id="other"))
        assert other.scope != first.scope
        assert len(list(directory.iterdir())) == 3
    finally:
        instance.close()


@pytest.mark.parametrize("damage", ["json", "limit", "prefix", "trailing", "oversize"])
def test_corrupt_plan_fails_closed_without_replacement(files, tmp_path, damage):
    directory = _directory(tmp_path)
    instance = EvidenceEventStore(*files)
    try:
        _plan(instance, directory)
        path = next(directory.iterdir())
        data = json.loads(path.read_bytes())
        if damage == "json":
            raw = b"not-json"
        elif damage == "trailing":
            raw = path.read_bytes() + b" "
        elif damage == "oversize":
            raw = b"x" * 65537
        else:
            data["limit" if damage == "limit" else "prefix_sha256"] = 9
            raw = json.dumps(data).encode()
        path.write_bytes(raw)
        with pytest.raises(ValueError):
            _plan(instance, directory)
        assert path.read_bytes() == raw
    finally:
        instance.close()


def test_changed_policy_and_snapshot_rejected(files, tmp_path):
    directory = _directory(tmp_path)
    instance = EvidenceEventStore(*files)
    try:
        _plan(instance, directory)
        policy = DayPolicy((ZoneChange(0, "Etc/UTC"),))
        with pytest.raises(ValueError, match="retained plan"):
            _plan(instance, directory, policy=policy)
        with pytest.raises(ValueError, match="snapshot mismatch"):
            _plan(instance, directory, scope=replace(_scope(instance), snapshot_sha256="f" * 64))
    finally:
        instance.close()


@pytest.mark.parametrize("language", ["en", "fa"])
def test_gallery_only_exposes_aggregate_quest(files, tmp_path, language):
    directory = _directory(tmp_path)
    instance = EvidenceEventStore(*files)
    try:
        daily = _plan(instance, directory)
        _commit(instance)
        progress = evaluate_from_store(instance, daily, NOW)
        report = evaluate_participation(
            instance, LEARNER, POLICY, NOW, review_sha256=R, audit_sha256=C
        )
        html = render_gallery(report, language=language, quest=progress)
        assert 'id="daily-quest"' in html
        assert "<bdi>1 / 2</bdi>" in html
        assert LEARNER not in html and EVENT not in html and daily.prefix_sha256 not in html
        with pytest.raises(ValueError, match="Quest report mismatch"):
            render_gallery(report, language=language, quest=replace(progress, evaluated_at=NOW + 1))
    finally:
        instance.close()


def test_disabled_plan_does_not_restart_when_limit_changes(files, tmp_path):
    directory = _directory(tmp_path)
    instance = EvidenceEventStore(*files)
    try:
        off = _plan(instance, directory, limit=0)
        assert off.kind == "off"
        assert _plan(instance, directory, limit=5) == off
    finally:
        instance.close()
