"""Read-only, versioned participation awards; never evidence of mastery."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from english_exam.m4_events import LearnerEvent, LearnerEventStore, UnitMetadata
from english_exam.m4_scheduler import DAY_SECONDS, MAX_EPOCH, next_interval, project_history

RULE_VERSION = "participation-v1"
DAY_POLICY_VERSION = "local-day-v1"
TIER = "base"


def _check_time(value: int) -> None:
    if type(value) is not int or not 0 <= value <= MAX_EPOCH:
        raise ValueError("Expected UTC integer epoch seconds")


@dataclass(frozen=True)
class ZoneChange:
    effective_at: int
    zone: str


@dataclass(frozen=True)
class DayPolicy:
    """Explicit UTC-effective IANA zone history; retain previous entries on travel."""

    changes: tuple[ZoneChange, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.changes, tuple) or not self.changes:
            raise ValueError("Expected a nonempty immutable zone history")
        previous = -1
        for change in self.changes:
            if not isinstance(change, ZoneChange):
                raise ValueError("Invalid zone change")
            _check_time(change.effective_at)
            if change.effective_at <= previous:
                raise ValueError("Zone changes must be strictly ordered")
            try:
                ZoneInfo(change.zone)
            except (ZoneInfoNotFoundError, ValueError, TypeError) as exc:
                raise ValueError("Expected an IANA time zone") from exc
            previous = change.effective_at
        if self.changes[0].effective_at != 0:
            raise ValueError("Zone history must start at epoch zero")

    def append_zone(self, change: ZoneChange, *, last_evaluated_at: int) -> "DayPolicy":
        """Append a future change without reinterpreting previously evaluated history."""
        _check_time(last_evaluated_at)
        if change.effective_at <= last_evaluated_at:
            raise ValueError("Zone change must follow the evaluated history")
        return DayPolicy((*self.changes, change))

    def local_day(self, timestamp: int) -> date:
        _check_time(timestamp)
        zone = next(
            change.zone for change in reversed(self.changes) if change.effective_at <= timestamp
        )
        try:
            return datetime.fromtimestamp(timestamp, UTC).astimezone(ZoneInfo(zone)).date()
        except (OverflowError, OSError) as exc:
            raise ValueError("Local date outside supported range") from exc


@dataclass(frozen=True)
class AwardScope:
    learner_id: str
    snapshot_sha256: str
    review_sha256: str
    audit_sha256: str


@dataclass(frozen=True)
class Award:
    scope: AwardScope
    rule_id: str
    rule_version: str
    tier: str
    earned_at: int
    evidence_event_ids: tuple[str, ...]

    @property
    def identity(self) -> tuple[AwardScope, str, str, str]:
        return self.scope, self.rule_id, self.rule_version, self.tier


@dataclass(frozen=True)
class Progress:
    rule_id: str
    tag: str
    count: int
    target: int | None
    award: Award | None = None
    locked_reason: str | None = None


@dataclass(frozen=True)
class WeeklyGoal:
    week_start: date
    as_of: date
    active_days: int
    target: int | None

    @property
    def reached(self) -> bool:
        return self.target is not None and self.active_days >= self.target


@dataclass(frozen=True)
class ParticipationReport:
    scope: AwardScope
    evaluated_at: int
    rule_version: str
    day_policy_version: str
    day_policy: DayPolicy
    progress: tuple[Progress, ...]
    weekly: WeeklyGoal


def _award(scope: AwardScope, rule: str, evidence: tuple[LearnerEvent, ...]) -> Award:
    return Award(
        scope,
        rule,
        RULE_VERSION,
        TIER,
        max(item.occurred_at for item in evidence),
        tuple(dict.fromkeys(item.event_id for item in evidence)),
    )


def _best_window(days: dict[int, LearnerEvent], new_day: int) -> tuple[LearnerEvent, ...]:
    # Only windows including the newly observed date can improve the historical best.
    candidates = (
        tuple(days[d] for d in range(start, start + 7) if d in days)
        for start in range(new_day - 6, new_day + 1)
    )
    return max(candidates, key=len)


def project_participation(
    events: tuple[LearnerEvent, ...],
    catalog: tuple[UnitMetadata, ...],
    scope: AwardScope,
    day_policy: DayPolicy,
    now: int,
    *,
    weekly_target: int | None = 5,
) -> ParticipationReport:
    """Project one committed history and its validated eligible metadata, without writes."""
    _check_time(now)
    if weekly_target is not None and (
        type(weekly_target) is not int or not 1 <= weekly_target <= 7
    ):
        raise ValueError("Weekly target must be 1–7 days or None")
    metadata = {item.key: item for item in catalog}
    if len(metadata) != len(catalog):
        raise ValueError("Duplicate eligible metadata")
    project_history(events, set(metadata), scope.learner_id, scope.snapshot_sha256)
    if len({event.event_id for event in events}) != len(events):
        raise ValueError("Duplicate event ID")
    if any(event.occurred_at > now for event in events):
        raise ValueError("Evaluation time precedes recorded practice")

    awards: dict[str, Award] = {}
    days: dict[int, LearnerEvent] = {}
    vocabulary: dict[str, LearnerEvent] = {}
    due: dict[tuple[str, str], tuple[LearnerEvent, int, int]] = {}
    credited_days: set[tuple[str, int]] = set()
    last_credit: dict[str, int] = {}
    review_evidence: list[LearnerEvent] = []
    review_count = 0
    best = 0
    latest: LearnerEvent | None = None

    for event in events:
        key = (event.artifact_sha256, event.unit_id)
        item = metadata[key]
        ordinal = day_policy.local_day(event.occurred_at).toordinal()
        if "first_step" not in awards:
            awards["first_step"] = _award(scope, "first_step", (event,))
        if ordinal not in days:
            days[ordinal] = event
            window = _best_window(days, ordinal)
            best = max(best, len(window))
            if len(window) >= 5 and "steady_learner" not in awards:
                awards["steady_learner"] = _award(scope, "steady_learner", window[:5])
        if item.kind == "vocabulary" and item.cluster_id not in vocabulary:
            vocabulary[item.cluster_id] = event
            if len(vocabulary) == 25:
                awards["word_explorer"] = _award(scope, "word_explorer", tuple(vocabulary.values()))

        prior = due.get(key)
        if prior is not None and event.occurred_at >= prior[2]:
            previous_event = prior[0]
            credit_key = (item.cluster_id, ordinal)
            last = last_credit.get(item.cluster_id)
            if credit_key not in credited_days and (
                last is None or event.occurred_at - last >= DAY_SECONDS
            ):
                credited_days.add(credit_key)
                last_credit[item.cluster_id] = event.occurred_at
                review_count += 1
                if review_count <= 25:
                    review_evidence.extend((previous_event, event))
                if review_count == 25:
                    awards["review_ranger"] = _award(scope, "review_ranger", tuple(review_evidence))
            if (
                latest is not None
                and event.occurred_at - latest.occurred_at >= 7 * DAY_SECONDS
                and "comeback" not in awards
            ):
                awards["comeback"] = _award(scope, "comeback", (latest, previous_event, event))
        interval = next_interval(prior[1] if prior else None, event.rating)
        due[key] = (event, interval, min(MAX_EPOCH, event.occurred_at + interval))
        if latest is None or event.occurred_at > latest.occurred_at:
            latest = event

    active = (
        ("first_step", "START", int(bool(events)), 1),
        ("steady_learner", "HABIT", best, 5),
        ("review_ranger", "REVIEW", review_count, 25),
        ("comeback", "RETURN", int("comeback" in awards), 1),
        ("word_explorer", "VOCAB", len(vocabulary), 25),
    )
    progress = tuple(
        Progress(rule, tag, count, target, awards.get(rule)) for rule, tag, count, target in active
    )
    progress += (
        Progress(
            "memory_keeper",
            "RETENTION",
            0,
            None,
            locked_reason="Validated delayed recall and exposure ledger required",
        ),
        Progress(
            "context_detective",
            "READING",
            0,
            None,
            locked_reason="Independently scored fresh reading tasks required",
        ),
        Progress(
            "exam_ready",
            "TRANSFER",
            0,
            None,
            locked_reason="Held-out exam-style evaluation required",
        ),
    )
    today = day_policy.local_day(now)
    start = today - timedelta(days=today.weekday())
    active_days = sum(start.toordinal() <= day <= today.toordinal() for day in days)
    return ParticipationReport(
        scope,
        now,
        RULE_VERSION,
        DAY_POLICY_VERSION,
        day_policy,
        progress,
        WeeklyGoal(start, today, active_days, weekly_target),
    )


def evaluate_participation(
    store: LearnerEventStore,
    learner_id: str,
    day_policy: DayPolicy,
    now: int,
    *,
    review_sha256: str,
    audit_sha256: str,
    weekly_target: int | None = 5,
) -> ParticipationReport:
    """Read a pinned store, retaining the existing eligibility and mapping checks."""
    catalog = store.adaptive_catalog(review_sha256, audit_sha256)
    scope = AwardScope(learner_id, store.snapshot_sha256, review_sha256, audit_sha256)
    return project_participation(
        store.history(learner_id), catalog, scope, day_policy, now, weekly_target=weekly_target
    )
