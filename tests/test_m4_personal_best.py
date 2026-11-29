from dataclasses import replace
from datetime import UTC, datetime

import pytest
import test_m4_pilot_v2

from english_exam.m4_achievements import AwardScope, DayPolicy, ZoneChange, evaluate_participation
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_gallery import render_gallery
from english_exam.m4_personal_best import compare_review_days, evaluate_personal_best
from english_exam.m4_quest_plans import retained_daily_plan, retained_review_history
from english_exam.m4_scheduler import DAY_SECONDS, replay_state

files = test_m4_pilot_v2.files
A, R, C = test_m4_pilot_v2.A, test_m4_pilot_v2.R, test_m4_pilot_v2.C
POLICY = DayPolicy((ZoneChange(0, "UTC"),))
DAY = DAY_SECONDS
NOW = int(datetime(2026, 11, 23, 12, tzinfo=UTC).timestamp())
LEARNER = "private-comparison-learner"


def _commit(store, name, at, seq):
    session = store.begin(LEARNER, f"private-event-{seq}", A, name)
    session.record_attempt()
    session.reveal()
    session.complete("again", at)


@pytest.fixture
def history(files, tmp_path):
    directory = tmp_path / "plans"
    directory.mkdir(mode=0o700)
    store = EvidenceEventStore(*files)
    scope = AwardScope(LEARNER, store.snapshot_sha256, R, C)
    try:
        _commit(store, "a", NOW - DAY, 1)
        _commit(store, "b", NOW - DAY, 2)
        for offset in range(4):
            at = NOW + offset * DAY
            daily = retained_daily_plan(store, scope, POLICY, at, directory, start_limit=2)
            assert daily.kind == "review"
            assert len(daily.opportunities) == 2
            _commit(store, "a", at, 3 + offset)
            if offset == 3:
                _commit(store, "b", at, 7)
        yield store, scope, directory
    finally:
        store.close()


def test_personal_best_replays_closed_days_only_without_writes(history):
    store, scope, directory = history
    now = NOW + 4 * DAY
    before = store.history(LEARNER), replay_state(store, LEARNER)
    saved = {path.name: path.read_bytes() for path in directory.iterdir()}
    result = evaluate_personal_best(store, scope, POLICY, now, directory)
    assert result.latest.completed == result.latest.target == 2
    assert result.prior_count == 3
    assert result.prior_best == 1
    assert result.new_best
    assert evaluate_personal_best(store, scope, POLICY, now, directory) == result
    assert (store.history(LEARNER), replay_state(store, LEARNER)) == before
    assert {path.name: path.read_bytes() for path in directory.iterdir()} == saved


def test_current_day_and_insufficient_sample(history):
    store, scope, directory = history
    result = evaluate_personal_best(store, scope, POLICY, NOW + 3 * DAY, directory)
    assert result.latest.completed == 1
    assert result.prior_count == 2
    assert result.prior_best is None
    assert not result.new_best


def test_different_limit_is_not_comparable_and_tie_is_not_record(history):
    store, scope, directory = history
    now = NOW + 4 * DAY
    reports = retained_review_history(store, scope, POLICY, now, directory, lookback_days=28)
    changed = replace(reports[0], plan=replace(reports[0].plan, limit=3))
    result = compare_review_days((changed, *reports[1:]), scope, POLICY, now)
    assert result.prior_count == 2
    assert result.prior_best is None
    tied = replace(reports[-1], completed_event_ids=reports[-1].completed_event_ids[:1])
    result = compare_review_days((*reports[:-1], tied), scope, POLICY, now)
    assert result.prior_best == 1
    assert not result.new_best


def test_scope_and_duplicate_date_fail_closed(history):
    store, scope, directory = history
    now = NOW + 4 * DAY
    reports = retained_review_history(store, scope, POLICY, now, directory, lookback_days=28)
    with pytest.raises(ValueError, match="scope or version"):
        compare_review_days(reports, replace(scope, learner_id="other"), POLICY, now)
    with pytest.raises(ValueError, match="Duplicate comparison date"):
        compare_review_days((*reports, reports[0]), scope, POLICY, now)


def test_missing_days_and_other_learner_not_zero(history):
    store, scope, directory = history
    now = NOW + 5 * DAY
    result = evaluate_personal_best(store, scope, POLICY, now, directory)
    assert result.prior_count == 3
    other = evaluate_personal_best(
        store, replace(scope, learner_id="other"), POLICY, now, directory
    )
    assert other.latest is None
    assert other.prior_count == 0


def test_zone_changes_and_old_days_excluded(history):
    store, scope, directory = history
    now = NOW + 4 * DAY
    policy = POLICY.append_zone(ZoneChange(now, "Asia/Tehran"), last_evaluated_at=now - 1)
    assert evaluate_personal_best(store, scope, policy, now, directory).latest is None
    assert evaluate_personal_best(store, scope, POLICY, now + 29 * DAY, directory).latest is None


def test_historical_corruption_not_silently_discarded(history):
    store, scope, directory = history
    path = sorted(directory.iterdir())[0]
    path.write_text("invalid", encoding="utf-8")
    with pytest.raises(ValueError):
        evaluate_personal_best(store, scope, POLICY, NOW + 4 * DAY, directory)


@pytest.mark.parametrize("language", ["en", "fa"])
def test_gallery_optional_aggregate_panel(history, language):
    store, scope, directory = history
    now = NOW + 4 * DAY
    report = evaluate_participation(
        store, LEARNER, POLICY, now, review_sha256=R, audit_sha256=C
    )
    personal = evaluate_personal_best(store, scope, POLICY, now, directory)
    assert 'id="personal-best"' not in render_gallery(report, language=language)
    html = render_gallery(report, language=language, personal_best=personal)
    assert 'id="personal-best"' in html
    assert "<bdi>2 / 2</bdi>" in html
    assert "<bdi>1 / 2</bdi>" in html
    assert LEARNER not in html and "private-event-" not in html
    assert scope.snapshot_sha256 not in html
    with pytest.raises(ValueError, match="Personal best report mismatch"):
        render_gallery(report, personal_best=replace(personal, evaluated_at=now + 1))
