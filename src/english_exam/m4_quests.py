"""Optional, bounded daily quest plans; no scoring or scheduler writes."""

import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import date
from typing import Literal

from english_exam.m4_achievements import AwardScope, DayPolicy, WeeklyGoal, project_participation
from english_exam.m4_events import LearnerEvent, LearnerEventStore, UnitMetadata
from english_exam.m4_scheduler import MAX_EPOCH, SCHEDULER_VERSION, project_history

QUEST_VERSION = "quests-v1"
QuestKind = Literal["review", "explore", "rest", "off"]


@dataclass(frozen=True)
class Opportunity:
    key: tuple[str, str]
    cluster_id: str
    prior_event_id: str | None


@dataclass(frozen=True)
class DailyPlan:
    scope: AwardScope
    policy: DayPolicy
    planned_at: int
    local_date: date
    prefix_sequence: int
    prefix_sha256: str
    limit: int
    kind: QuestKind
    opportunities: tuple[Opportunity, ...]
    quest_version: str = QUEST_VERSION
    scheduler_version: str = SCHEDULER_VERSION


@dataclass(frozen=True)
class QuestProgress:
    plan: DailyPlan
    evaluated_at: int
    completed_event_ids: tuple[str, ...]
    expired: bool
    weekly: WeeklyGoal

    @property
    def target(self) -> int:
        return len(self.plan.opportunities)

    @property
    def completed(self) -> int:
        return len(self.completed_event_ids)

    @property
    def reached(self) -> bool:
        return self.target > 0 and self.completed == self.target


def _validate_time(now: int) -> None:
    if type(now) is not int or not 0 <= now <= MAX_EPOCH:
        raise ValueError("Expected UTC integer epoch seconds")


def _history_digest(events: tuple[LearnerEvent, ...]) -> str:
    payload = json.dumps([asdict(event) for event in events], sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def plan_daily_quest(
    events: tuple[LearnerEvent, ...],
    catalog: tuple[UnitMetadata, ...],
    scope: AwardScope,
    policy: DayPolicy,
    now: int,
    *,
    limit: int = 5,
) -> DailyPlan:
    """Freeze a small set of exact eligible opportunities at a chosen start time."""
    _validate_time(now)
    if type(limit) is not int or not 0 <= limit <= 10:
        raise ValueError("Daily limit must be 0–10")
    metadata = {item.key: item for item in catalog}
    if len(metadata) != len(catalog):
        raise ValueError("Duplicate eligible metadata")
    states = project_history(events, set(metadata), scope.learner_id, scope.snapshot_sha256)
    if len({event.event_id for event in events}) != len(events):
        raise ValueError("Duplicate event ID")
    if any(event.occurred_at > now for event in events):
        raise ValueError("Plan time precedes recorded practice")
    latest = {(event.artifact_sha256, event.unit_id): event for event in events}
    due = sorted(
        (state for state in states if state.due_at <= now),
        key=lambda state: (state.due_at, state.artifact_sha256, state.unit_id),
    )
    selected: list[Opportunity] = []
    clusters: set[str] = set()
    prompts: set[tuple[str, str]] = set()
    kind: QuestKind = "off" if limit == 0 else "rest"
    if limit and due:
        kind = "review"
        for state in due:
            item = metadata[(state.artifact_sha256, state.unit_id)]
            prompt = (item.unit_type, item.prompt_sha256)
            if item.cluster_id in clusters or prompt in prompts:
                continue
            selected.append(Opportunity(item.key, item.cluster_id, latest[item.key].event_id))
            clusters.add(item.cluster_id)
            prompts.add(prompt)
            if len(selected) == limit:
                break
    elif limit:
        # Exploration is optional and never replaces an outstanding due review.
        clusters = {metadata[key].cluster_id for key in latest}
        prompts = {(metadata[key].unit_type, metadata[key].prompt_sha256) for key in latest}
        for item in sorted(catalog, key=lambda item: (-item.source_count, item.key)):
            prompt = (item.unit_type, item.prompt_sha256)
            if item.cluster_id in clusters or prompt in prompts:
                continue
            selected.append(Opportunity(item.key, item.cluster_id, None))
            clusters.add(item.cluster_id)
            prompts.add(prompt)
            if len(selected) == limit:
                break
        if selected:
            kind = "explore"
    return DailyPlan(
        scope,
        policy,
        now,
        policy.local_day(now),
        events[-1].sequence if events else 0,
        _history_digest(events),
        limit,
        kind,
        tuple(selected),
    )


def evaluate_daily_quest(
    plan: DailyPlan,
    events: tuple[LearnerEvent, ...],
    catalog: tuple[UnitMetadata, ...],
    now: int,
    *,
    weekly_target: int | None = 5,
) -> QuestProgress:
    """Replay the same frozen plan; no retroactive or duplicate opportunity credit."""
    _validate_time(now)
    if now < plan.planned_at:
        raise ValueError("Evaluation precedes plan")
    prefix = tuple(event for event in events if event.sequence <= plan.prefix_sequence)
    expected = plan_daily_quest(
        prefix, catalog, plan.scope, plan.policy, plan.planned_at, limit=plan.limit
    )
    if expected != plan:
        raise ValueError("Quest plan or history prefix mismatch")
    participation = project_participation(
        events, catalog, plan.scope, plan.policy, now, weekly_target=weekly_target
    )
    remaining = {item.key for item in plan.opportunities}
    completed = []
    for event in events:
        key = (event.artifact_sha256, event.unit_id)
        if event.sequence <= plan.prefix_sequence or key not in remaining:
            continue
        # The first later event consumes the original opportunity, even if not credited.
        remaining.remove(key)
        if (
            event.occurred_at >= plan.planned_at
            and plan.policy.local_day(event.occurred_at) == plan.local_date
        ):
            completed.append(event.event_id)
    return QuestProgress(
        plan,
        now,
        tuple(completed),
        plan.policy.local_day(now) != plan.local_date,
        participation.weekly,
    )


def plan_from_store(
    store: LearnerEventStore,
    learner_id: str,
    policy: DayPolicy,
    now: int,
    *,
    review_sha256: str,
    audit_sha256: str,
    limit: int = 5,
) -> DailyPlan:
    """Use validated pinned cluster metadata and one captured history."""
    catalog = store.adaptive_catalog(review_sha256, audit_sha256)
    scope = AwardScope(learner_id, store.snapshot_sha256, review_sha256, audit_sha256)
    return plan_daily_quest(store.history(learner_id), catalog, scope, policy, now, limit=limit)


def evaluate_from_store(
    store: LearnerEventStore,
    plan: DailyPlan,
    now: int,
    *,
    weekly_target: int | None = 5,
) -> QuestProgress:
    """Evaluate the same plan against a matching pinned store."""
    scope = plan.scope
    if scope.snapshot_sha256 != store.snapshot_sha256:
        raise ValueError("Quest snapshot mismatch")
    catalog = store.adaptive_catalog(scope.review_sha256, scope.audit_sha256)
    return evaluate_daily_quest(
        plan, store.history(scope.learner_id), catalog, now, weekly_target=weekly_target
    )
