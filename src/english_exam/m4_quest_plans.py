"""Private immutable daily plan sidecars for the opt-in local pilot."""

import argparse
import hashlib
import json
import os
import stat
from dataclasses import asdict
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_achievements import AwardScope, DayPolicy, ZoneChange
from english_exam.m4_events import LearnerEvent, LearnerEventStore, UnitMetadata
from english_exam.m4_quests import DailyPlan, QuestProgress, evaluate_daily_quest, plan_daily_quest

_MAX_BYTES = 65536


def parse_zone(value: str) -> ZoneChange:
    try:
        effective, name = value.split("=", 1)
        return ZoneChange(int(effective), name)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected UTC_EPOCH=IANA_ZONE") from exc


def _canonical(value: object) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode(
        "utf-8"
    )


def _encode(plan: DailyPlan) -> bytes:
    data = asdict(plan)
    data["local_date"] = plan.local_date.isoformat()
    return _canonical(data) + b"\n"


def _path(directory: Path, scope: AwardScope, policy: DayPolicy, now: int) -> Path:
    directory = directory.resolve(strict=True)
    if not directory.is_dir():
        raise ValueError("Quest directory must exist")
    if os.name == "posix" and stat.S_IMODE(directory.stat().st_mode) & 0o077:
        raise ValueError("Quest directory must be private")
    scope_digest = hashlib.sha256(_canonical(asdict(scope))).hexdigest()
    return directory / f"{scope_digest}-{policy.local_day(now).isoformat()}.json"


def _read(
    path: Path,
    events: tuple[LearnerEvent, ...],
    catalog: tuple[UnitMetadata, ...],
    scope: AwardScope,
    policy: DayPolicy,
    now: int,
    *,
    expected_day: date | None = None,
) -> DailyPlan | None:
    try:
        mode = path.lstat().st_mode
    except FileNotFoundError:
        return None
    if not stat.S_ISREG(mode) or (os.name == "posix" and stat.S_IMODE(mode) & 0o077):
        raise ValueError("Expected a private regular quest file")
    with path.open("rb") as source:
        raw = source.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES:
        raise ValueError("Quest file too large")
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise TypeError("Invalid quest file")
    start = data.get("planned_at")
    sequence = data.get("prefix_sequence")
    limit = data.get("limit")
    if type(start) is not int or type(sequence) is not int or not 0 <= start <= now:
        raise ValueError("Invalid quest watermark")
    if sequence < 0:
        raise ValueError("Invalid quest watermark")
    prefix = tuple(event for event in events if event.sequence <= sequence)
    expected = plan_daily_quest(prefix, catalog, scope, policy, start, limit=limit)
    day = expected_day if expected_day is not None else policy.local_day(now)
    if expected.local_date != day or _encode(expected) != raw:
        raise ValueError("Quest file does not match the retained plan")
    evaluate_daily_quest(expected, events, catalog, now)
    return expected


def retained_daily_plan(
    store: LearnerEventStore,
    scope: AwardScope,
    policy: DayPolicy,
    now: int,
    directory: Path,
    *,
    start_limit: int | None = None,
) -> DailyPlan | None:
    """Load today's plan; only an explicit start limit may create a missing plan."""
    if scope.snapshot_sha256 != store.snapshot_sha256:
        raise ValueError("Quest snapshot mismatch")
    if start_limit is not None and (type(start_limit) is not int or not 0 <= start_limit <= 10):
        raise ValueError("Daily limit must be 0–10")
    path = _path(directory, scope, policy, now)
    catalog = store.adaptive_catalog(scope.review_sha256, scope.audit_sha256)
    events = store.history(scope.learner_id)
    existing = _read(path, events, catalog, scope, policy, now)
    if existing is not None or start_limit is None:
        return existing
    plan = plan_daily_quest(events, catalog, scope, policy, now, limit=start_limit)
    payload = _encode(plan)
    if len(payload) > _MAX_BYTES:
        raise ValueError("Quest file too large")
    # Write completely in a private temporary directory, then publish without replacement.
    with TemporaryDirectory(dir=path.parent) as temp:
        staging = Path(temp) / "plan.json"
        descriptor = os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "wb") as target:
            target.write(payload)
            target.flush()
            os.fsync(target.fileno())
        try:
            os.link(staging, path)
        except FileExistsError:
            winner = _read(path, events, catalog, scope, policy, now)
            if winner is None:
                raise ValueError("Quest file disappeared") from None
            return winner
    return plan


def retained_review_history(
    store: LearnerEventStore,
    scope: AwardScope,
    policy: DayPolicy,
    now: int,
    directory: Path,
    *,
    lookback_days: int,
) -> tuple[QuestProgress, ...]:
    """Read closed review plans only, with one captured history and no file writes."""
    if scope.snapshot_sha256 != store.snapshot_sha256:
        raise ValueError("Quest snapshot mismatch")
    if type(lookback_days) is not int or not 1 <= lookback_days <= 28:
        raise ValueError("Expected lookback of 1–28 days")
    today = policy.local_day(now)
    current = _path(directory, scope, policy, now)
    # This first comparison version intentionally excludes zone-history changes.
    if len(policy.changes) != 1:
        return ()
    prefix = current.name.removesuffix(f"{today.isoformat()}.json")
    catalog = store.adaptive_catalog(scope.review_sha256, scope.audit_sha256)
    events = store.history(scope.learner_id)
    reports = []
    for offset in range(lookback_days, 0, -1):
        day = today - timedelta(days=offset)
        path = current.parent / f"{prefix}{day.isoformat()}.json"
        plan = _read(path, events, catalog, scope, policy, now, expected_day=day)
        if plan is not None and plan.kind == "review":
            reports.append(evaluate_daily_quest(plan, events, catalog, now))
    return tuple(reports)
