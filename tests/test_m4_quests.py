from dataclasses import replace
from datetime import UTC, datetime

import pytest

from english_exam.m4_achievements import AwardScope, DayPolicy, ZoneChange
from english_exam.m4_events import LearnerEvent, UnitMetadata
from english_exam.m4_quests import evaluate_daily_quest, plan_daily_quest

A = "a" * 64
S = "b" * 64
SCOPE = AwardScope("local", S, "c" * 64, "d" * 64)
POLICY = DayPolicy((ZoneChange(0, "UTC"),))
NOW = int(datetime(2026, 11, 23, 12, tzinfo=UTC).timestamp())


def unit(name, cluster=None, prompt=None, count=1):
    return UnitMetadata(
        A, name, cluster or name, "vocabulary", count, "MEANING_RECALL", prompt or name
    )


def event(seq, name, at, rating="again"):
    return LearnerEvent(seq, f"e-{seq}", "local", S, A, name, at, rating)


def plan(events, catalog, *, now=NOW, limit=5, policy=POLICY):
    return plan_daily_quest(tuple(events), tuple(catalog), SCOPE, policy, now, limit=limit)


def evaluate(daily, events, catalog, *, now=NOW, target=5):
    return evaluate_daily_quest(daily, tuple(events), tuple(catalog), now, weekly_target=target)


def test_review_first_and_fixed_denominator():
    catalog = [unit("a"), unit("b"), unit("new")]
    history = [event(1, "a", NOW - 600), event(2, "b", NOW - 599)]
    daily = plan(history, catalog)
    assert daily.kind == "review"
    assert [item.key for item in daily.opportunities] == [(A, "a")]
    assert daily.opportunities[0].prior_event_id == "e-1"
    history += [event(3, "b", NOW + 1), event(4, "a", NOW + 2)]
    progress = evaluate(daily, history, catalog, now=NOW + 2)
    assert progress.target == progress.completed == 1
    assert progress.completed_event_ids == ("e-4",)
    assert progress.reached
    assert evaluate(daily, history, catalog, now=NOW + 2) == progress


def test_cap_and_duplicate_cluster_or_prompt():
    catalog = [unit("a", "same"), unit("b", "same"), unit("c", prompt="p"), unit("d", prompt="p")]
    history = [event(i, item.unit_id, NOW - 600) for i, item in enumerate(catalog, 1)]
    daily = plan(history, catalog)
    assert [item.key for item in daily.opportunities] == [(A, "a"), (A, "c")]
    assert len(plan(history, catalog, limit=1).opportunities) == 1


def test_explore_only_distinct_unseen_clusters_and_prompts():
    catalog = [
        unit("old", "seen"),
        unit("same", "seen", count=9),
        unit("dup", prompt="old", count=8),
        unit("new", count=7),
        unit("other", prompt="new", count=6),
    ]
    history = [event(1, "old", NOW - 1)]
    daily = plan(history, catalog)
    assert daily.kind == "explore"
    assert [item.key for item in daily.opportunities] == [(A, "new")]
    assert daily.opportunities[0].prior_event_id is None


@pytest.mark.parametrize("rating", ["again", "hard", "good", "easy"])
def test_completion_is_participation_not_rating(rating):
    catalog = [unit("a")]
    daily = plan([], catalog)
    history = [event(1, "a", NOW, rating), event(2, "a", NOW + 600)]
    progress = evaluate(daily, history, catalog, now=NOW + 600)
    assert progress.completed_event_ids == ("e-1",)
    assert progress.weekly.active_days == 1


def test_late_commit_consumes_without_credit():
    catalog = [unit("a")]
    history = [event(1, "a", NOW - 1200)]
    daily = plan(history, catalog)
    history += [event(2, "a", NOW - 1), event(3, "a", NOW + 600)]
    assert evaluate(daily, history, catalog, now=NOW + 600).completed == 0


def test_local_day_expiry_retains_completion():
    catalog = [unit("a"), unit("b")]
    daily = plan([], catalog)
    history = [event(1, "a", NOW), event(2, "b", NOW + 43200)]
    progress = evaluate(daily, history, catalog, now=NOW + 43200)
    assert progress.expired
    assert progress.completed == 1
    assert not progress.reached
    assert progress.weekly.active_days == 2


def test_iana_boundary_not_utc_midnight():
    catalog = [unit("a")]
    policy = DayPolicy((ZoneChange(0, "Asia/Tehran"),))
    daily = plan([], catalog, now=NOW + 8 * 3600, policy=policy)
    progress = evaluate(daily, [event(1, "a", NOW + 9 * 3600)], catalog, now=NOW + 9 * 3600)
    assert progress.expired
    assert progress.completed == 0


def test_off_and_rest_have_no_success_or_failure():
    catalog = [unit("a")]
    history = [event(1, "a", NOW - 1)]
    for daily, kind in [(plan(history, catalog), "rest"), (plan([], catalog, limit=0), "off")]:
        assert daily.kind == kind
        progress = evaluate(daily, history, catalog, target=None)
        assert not progress.reached
        assert progress.target == 0
        assert progress.weekly.target is None


@pytest.mark.parametrize("limit", [-1, 11, True, 1.5])
def test_bad_limit(limit):
    with pytest.raises(ValueError, match="Daily limit"):
        plan([], [], limit=limit)


def test_invalid_scope_duplicate_and_future():
    catalog = [unit("a")]
    with pytest.raises(ValueError, match="outside eligible"):
        plan([event(1, "blocked", NOW)], catalog)
    with pytest.raises(ValueError, match="Duplicate eligible metadata"):
        plan([], catalog + catalog)
    with pytest.raises(ValueError, match="precedes recorded"):
        plan([event(1, "a", NOW + 1)], catalog)
    with pytest.raises(ValueError, match="Duplicate event ID"):
        first = event(1, "a", NOW)
        plan([first, replace(first, sequence=2)], catalog)


def test_plan_tampering_and_prefix_change_rejected():
    catalog = [unit("a")]
    history = [event(1, "a", NOW - 600)]
    daily = plan(history, catalog)
    with pytest.raises(ValueError, match="prefix mismatch"):
        evaluate(replace(daily, opportunities=()), history, catalog)
    with pytest.raises(ValueError, match="prefix mismatch"):
        evaluate(daily, [replace(history[0], rating="hard")], catalog)
    with pytest.raises(ValueError, match="prefix mismatch"):
        evaluate(daily, [], catalog)
    with pytest.raises(ValueError, match="precedes plan"):
        evaluate(daily, history, catalog, now=NOW - 1)
