"""Private comparable review participation; not a mastery or reward score."""

from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

from english_exam.m4_achievements import AwardScope, DayPolicy
from english_exam.m4_events import LearnerEventStore
from english_exam.m4_quest_plans import retained_review_history
from english_exam.m4_quests import QUEST_VERSION, QuestProgress
from english_exam.m4_scheduler import SCHEDULER_VERSION

PERSONAL_BEST_VERSION = "personal-best-v1"
LOOKBACK_DAYS = 28
MIN_PRIOR_DAYS = 3


@dataclass(frozen=True)
class ReviewDay:
    local_date: date
    completed: int
    target: int
    limit: int


@dataclass(frozen=True)
class PersonalBestReport:
    scope: AwardScope
    policy: DayPolicy
    evaluated_at: int
    latest: ReviewDay | None
    prior_count: int
    prior_best: int | None
    version: str = PERSONAL_BEST_VERSION

    @property
    def new_best(self) -> bool:
        return (
            self.latest is not None
            and self.prior_best is not None
            and self.latest.completed > self.prior_best
        )


def compare_review_days(
    reports: tuple[QuestProgress, ...],
    scope: AwardScope,
    policy: DayPolicy,
    now: int,
) -> PersonalBestReport:
    """Compare the latest closed review day with matching earlier retained plans."""
    today = policy.local_day(now)
    days: dict[date, ReviewDay] = {}
    if len(policy.changes) != 1:
        return PersonalBestReport(scope, policy, now, None, 0, None)
    for result in reports:
        plan = result.plan
        if (
            plan.scope != scope
            or plan.policy != policy
            or plan.quest_version != QUEST_VERSION
            or plan.scheduler_version != SCHEDULER_VERSION
            or result.evaluated_at != now
        ):
            raise ValueError("Personal comparison scope or version mismatch")
        if (
            not result.expired
            or not today - timedelta(days=LOOKBACK_DAYS) <= plan.local_date < today
        ):
            continue
        if plan.kind != "review":
            continue
        if plan.local_date in days:
            raise ValueError("Duplicate comparison date")
        if not 0 <= result.completed <= result.target <= plan.limit <= 10 or result.target == 0:
            raise ValueError("Invalid comparison denominator")
        days[plan.local_date] = ReviewDay(
            plan.local_date, result.completed, result.target, plan.limit
        )
    if not days:
        return PersonalBestReport(scope, policy, now, None, 0, None)
    latest = days.pop(max(days))
    comparable = [
        day.completed
        for day in days.values()
        if (day.target, day.limit) == (latest.target, latest.limit)
    ]
    best = max(comparable) if len(comparable) >= MIN_PRIOR_DAYS else None
    return PersonalBestReport(scope, policy, now, latest, len(comparable), best)


def evaluate_personal_best(
    store: LearnerEventStore,
    scope: AwardScope,
    policy: DayPolicy,
    now: int,
    directory: Path,
) -> PersonalBestReport:
    """Use only the retained plans verified against the pinned learner history."""
    reports = retained_review_history(
        store, scope, policy, now, directory, lookback_days=LOOKBACK_DAYS
    )
    return compare_review_days(reports, scope, policy, now)
