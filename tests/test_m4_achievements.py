from dataclasses import replace
from datetime import UTC, date, datetime

import pytest
import test_m4_pilot_v2

from english_exam.m4_achievements import (
    RULE_VERSION,
    AwardScope,
    DayPolicy,
    ZoneChange,
    evaluate_participation,
    project_participation,
)
from english_exam.m4_events import LearnerEvent, UnitMetadata
from english_exam.m4_scheduler import DAY_SECONDS, replay_state

files = test_m4_pilot_v2.files
store = test_m4_pilot_v2.store

A = "a" * 64
S = "b" * 64
R = "c" * 64
C = "d" * 64
SCOPE = AwardScope("local", S, R, C)
POLICY = DayPolicy((ZoneChange(0, "UTC"),))
DAY = DAY_SECONDS
MONDAY = int(datetime(2026, 11, 23, tzinfo=UTC).timestamp())


def _unit(unit, cluster=None, kind="vocabulary"):
    return UnitMetadata(A, unit, cluster or unit, kind, 1, "MEANING_RECALL", "e" * 64)


def _event(index, unit, at, rating="again"):
    return LearnerEvent(index, f"event-{index}", "local", S, A, unit, at, rating)


def _report(events, catalog, *, now=None, policy=POLICY, target=5):
    if now is None:
        now = max((event.occurred_at for event in events), default=MONDAY)
    return project_participation(
        tuple(events), tuple(catalog), SCOPE, policy, now, weekly_target=target
    )


def _by_id(report):
    return {item.rule_id: item for item in report.progress}


def test_empty_and_locked_evidence_rules():
    report = _report([], [_unit("a")], target=None)
    assert report.rule_version == RULE_VERSION
    assert report.weekly.active_days == 0
    assert not report.weekly.reached
    assert all(item.award is None and item.count == 0 for item in report.progress)
    assert {item.rule_id for item in report.progress if item.locked_reason} == {
        "memory_keeper",
        "context_detective",
        "exam_ready",
    }


@pytest.mark.parametrize("rating", ["again", "hard", "good", "easy"])
def test_first_step_independent_of_rating(rating):
    event = _event(1, "a", MONDAY, rating)
    report = _report([event], [_unit("a")])
    award = _by_id(report)["first_step"].award
    assert award.evidence_event_ids == (event.event_id,)
    assert award.earned_at == MONDAY
    assert award.identity == (SCOPE, "first_step", RULE_VERSION, "base")
    assert _report([event], [_unit("a")]) == report


def test_flexible_habit_and_weekly_reset_without_losing_award():
    events = [_event(i, "a", MONDAY + offset * DAY) for i, offset in enumerate((0, 1, 3, 5, 6), 1)]
    before = _report(events[:-1], [_unit("a")])
    assert _by_id(before)["steady_learner"].award is None
    assert before.weekly.active_days == 4
    report = _report(events, [_unit("a")])
    earned = _by_id(report)["steady_learner"].award
    assert len(earned.evidence_event_ids) == 5
    assert report.weekly.reached
    later = _report(events, [_unit("a")], now=MONDAY + 7 * DAY, target=2)
    assert later.weekly.week_start == date(2026, 11, 30)
    assert later.weekly.active_days == 0
    assert not later.weekly.reached
    assert _by_id(later)["steady_learner"].award == earned


def test_many_clicks_on_one_day_do_not_make_habit_or_review_award():
    events = [_event(i, "a", MONDAY + i * 600) for i in range(1, 41)]
    p = _by_id(_report(events, [_unit("a")]))
    assert p["steady_learner"].count == 1
    assert p["review_ranger"].count == 1
    assert p["review_ranger"].award is None


def test_due_boundary_and_early_review_reschedules():
    events = [
        _event(1, "a", MONDAY),
        _event(2, "a", MONDAY + 599),
        _event(3, "a", MONDAY + 600),
        _event(4, "a", MONDAY + 1200),
    ]
    assert _by_id(_report(events[:-1], [_unit("a")]))["review_ranger"].count == 0
    assert _by_id(_report(events, [_unit("a")]))["review_ranger"].count == 1


def test_review_cluster_cooldown_across_midnight_and_duplicate_units():
    midnight = MONDAY + DAY
    events = [
        _event(1, "a", midnight - 1800),
        _event(2, "b", midnight - 1200),
        _event(3, "a", midnight - 600),
        _event(4, "b", midnight),
        _event(5, "b", midnight + DAY - 600),
    ]
    catalog = [_unit("a", "same"), _unit("b", "same")]
    assert _by_id(_report(events[:-1], catalog))["review_ranger"].count == 1
    assert _by_id(_report(events, catalog))["review_ranger"].count == 2


def test_review_and_vocabulary_thresholds_stable_after_later_events():
    catalog = [_unit(str(i)) for i in range(26)]
    initial = [_event(i + 1, str(i), MONDAY) for i in range(26)]
    reviews = [_event(i + 27, str(i), MONDAY + 600) for i in range(26)]
    before = _by_id(_report(initial + reviews[:24], catalog))
    assert before["review_ranger"].award is None
    assert before["word_explorer"].award is not None
    at_threshold = _by_id(_report(initial + reviews[:25], catalog))
    after = _by_id(_report(initial + reviews, catalog))
    assert after["review_ranger"].award == at_threshold["review_ranger"].award
    assert len(after["review_ranger"].award.evidence_event_ids) == 50
    assert after["review_ranger"].count == 26
    assert len(after["word_explorer"].award.evidence_event_ids) == 25
    assert after["word_explorer"].award == before["word_explorer"].award


def test_vocabulary_excludes_other_kinds_and_duplicate_clusters():
    catalog = [_unit("a", "same"), _unit("b", "same"), _unit("c", kind="grammar")]
    events = [_event(i, unit, MONDAY) for i, unit in enumerate(("a", "b", "c"), 1)]
    assert _by_id(_report(events, catalog))["word_explorer"].count == 1


def test_comeback_requires_due_and_gap_from_all_practice():
    catalog = [_unit("a"), _unit("b")]
    first = _event(1, "a", MONDAY)
    early = _event(2, "a", MONDAY + 7 * DAY - 1)
    assert _by_id(_report([first, early], catalog))["comeback"].award is None
    at = _event(2, "a", MONDAY + 7 * DAY)
    p = _by_id(_report([first, at], catalog))["comeback"]
    assert p.award.evidence_event_ids == (first.event_id, at.event_id)
    intervening = _event(2, "b", MONDAY + 6 * DAY)
    later = replace(at, sequence=3, event_id="event-3")
    assert _by_id(_report([first, intervening, later], catalog))["comeback"].award is None
    new = replace(at, unit_id="b")
    assert _by_id(_report([first, new], catalog))["comeback"].award is None


def test_zone_history_effective_boundary_and_no_retroactive_change():
    boundary = MONDAY + 22 * 3600
    east = DayPolicy((ZoneChange(0, "Asia/Tehran"),))
    changed = east.append_zone(
        ZoneChange(boundary, "America/New_York"), last_evaluated_at=boundary - 1
    )
    assert changed.local_day(boundary - 1) == date(2026, 11, 24)
    assert changed.local_day(boundary) == date(2026, 11, 23)
    assert east.local_day(boundary) == date(2026, 11, 24)
    with pytest.raises(ValueError, match="follow the evaluated history"):
        east.append_zone(ZoneChange(boundary, "UTC"), last_evaluated_at=boundary)
    # The previously observed local day is not remapped after travel.
    events = [_event(1, "a", boundary - 1), _event(2, "b", boundary)]
    report = _report(events, [_unit("a"), _unit("b")], policy=changed)
    assert _by_id(report)["steady_learner"].count == 2
    assert report.weekly.active_days == 1


def test_dst_repeated_hour_is_one_local_date():
    policy = DayPolicy((ZoneChange(0, "America/New_York"),))
    before = int(datetime(2026, 11, 1, 5, 30, tzinfo=UTC).timestamp())
    after = before + 3600
    events = [_event(1, "a", before), _event(2, "a", after)]
    assert policy.local_day(before) == policy.local_day(after) == date(2026, 11, 1)
    assert _by_id(_report(events, [_unit("a")], policy=policy))["steady_learner"].count == 1


@pytest.mark.parametrize(
    "changes",
    [
        (),
        (ZoneChange(1, "UTC"),),
        (ZoneChange(0, "Not/AZone"),),
        (ZoneChange(0, "UTC"), ZoneChange(0, "UTC")),
        (ZoneChange(True, "UTC"),),
    ],
)
def test_invalid_zone_history(changes):
    with pytest.raises(ValueError):
        DayPolicy(changes)


def test_invalid_zone_change_type():
    with pytest.raises(TypeError, match="Invalid zone change"):
        DayPolicy(("UTC",))


@pytest.mark.parametrize("target", [0, 8, True, 2.5])
def test_invalid_target(target):
    with pytest.raises(ValueError, match="Weekly target"):
        _report([], [], target=target)


@pytest.mark.parametrize(
    ("field", "value"),
    [("unit_id", "blocked"), ("learner_id", "other"), ("snapshot_sha256", "f" * 64)],
)
def test_invalid_scope_or_gated_event(field, value):
    event = replace(_event(1, "a", MONDAY), **{field: value})
    with pytest.raises(ValueError, match="outside eligible"):
        _report([event], [_unit("a")])


def test_duplicate_future_and_backdated_history_fails_closed():
    event = _event(1, "a", MONDAY)
    with pytest.raises(ValueError, match="Duplicate event ID"):
        _report([event, replace(event, sequence=2)], [_unit("a")])
    with pytest.raises(ValueError, match="Duplicate eligible metadata"):
        _report([event], [_unit("a"), _unit("a")])
    with pytest.raises(ValueError, match="Evaluation time"):
        _report([event], [_unit("a")], now=MONDAY - 1)
    with pytest.raises(ValueError, match="Backdated event"):
        _report([event, _event(2, "a", MONDAY - 1)], [_unit("a")])


def test_cross_unit_late_commit_keeps_earned_evidence():
    catalog = [_unit("a"), _unit("b")]
    first = _event(1, "a", MONDAY + DAY)
    report = _by_id(_report([first], catalog))
    later = _event(2, "b", MONDAY)
    updated = _by_id(_report([first, later], catalog))
    assert updated["first_step"].award == report["first_step"].award
    assert updated["steady_learner"].count == 2


def test_real_store_projection_no_mutation_or_legacy_evidence_inference(store):
    session = store.begin("local", "event-1", A, "a")
    session.record_attempt()
    session.reveal()
    session.complete("again", MONDAY)
    before = store.history("local"), replay_state(store, "local"), store.evidence_history("local")
    report = evaluate_participation(
        store, "local", POLICY, MONDAY, review_sha256=R, audit_sha256=C
    )
    assert _by_id(report)["first_step"].award is not None
    assert _by_id(report)["memory_keeper"].locked_reason
    assert (
        store.history("local"), replay_state(store, "local"), store.evidence_history("local")
    ) == before
    other = evaluate_participation(
        store, "other", POLICY, MONDAY, review_sha256=R, audit_sha256=C
    )
    assert _by_id(other)["first_step"].award is None
    with pytest.raises(ValueError, match="Unknown cluster mapping"):
        evaluate_participation(store, "local", POLICY, MONDAY, review_sha256=S, audit_sha256=C)


def test_award_identity_and_evidence_survive_future_zone_change():
    events = [_event(i, "a", MONDAY + i * DAY) for i in range(1, 6)]
    now = MONDAY + 5 * DAY
    before = _by_id(_report(events, [_unit("a")], now=now))["steady_learner"].award
    policy = POLICY.append_zone(ZoneChange(now + 1, "Asia/Tehran"), last_evaluated_at=now)
    after = _by_id(_report(events, [_unit("a")], now=now + DAY, policy=policy))[
        "steady_learner"
    ].award
    assert before == after
    assert replace(before, rule_version="participation-v2").identity != before.identity
    assert replace(before, tier="other").identity != before.identity
    different_scope = replace(SCOPE, review_sha256="f" * 64)
    assert replace(before, scope=different_scope).identity != before.identity


@pytest.mark.parametrize("rating", ["again", "hard", "good", "easy"])
def test_due_completion_rating_is_not_a_reward_weight(rating):
    initial = _event(1, "a", MONDAY, "good")
    review = _event(2, "a", MONDAY + 2 * DAY, rating)
    report = _by_id(_report([initial, review], [_unit("a")]))
    assert report["review_ranger"].count == 1
