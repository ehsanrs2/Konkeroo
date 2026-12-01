from dataclasses import replace

import pytest
import test_m4_achievements
import test_m4_demo

from english_exam import m4_gallery, m4_pilot_v2
from english_exam.m4_progression import MILESTONES, project_progression, render_demo_panel

workspace = test_m4_demo.workspace
_report = test_m4_achievements._report
_unit = test_m4_achievements._unit
_event = test_m4_achievements._event
DAY = test_m4_achievements.DAY
MONDAY = test_m4_achievements.MONDAY


def test_empty_and_full_projection_from_actual_engine():
    catalog = [_unit(str(i)) for i in range(25)]
    empty = project_progression(_report([], catalog))
    assert (empty.xp, empty.level, empty.earned) == (0, 1, ())
    initial = [_event(i + 1, str(i), MONDAY) for i in range(25)]
    reviews = [_event(i + 26, str(i), MONDAY + 600) for i in range(25)]
    extra = [_event(51 + i, "0", MONDAY + d * DAY) for i, d in enumerate((1, 2, 3, 4, 11))]
    events = initial + reviews + extra
    report = _report(events, catalog)
    result = project_progression(report)
    assert (result.xp, result.level, result.earned) == (500, 6, MILESTONES)
    assert (
        project_progression(_report(events, catalog, now=MONDAY + 20 * DAY, target=None)) == result
    )
    assert project_progression(replace(report, progress=tuple(reversed(report.progress)))) == result


@pytest.mark.parametrize("rating", ["again", "hard", "good", "easy"])
def test_first_milestone_not_rating_or_repeat_reward(rating):
    events = [_event(i, "a", MONDAY + i, rating) for i in range(1, 21)]
    result = project_progression(_report(events, [_unit("a")]))
    assert (result.xp, result.level, result.earned) == (100, 2, ("first_step",))


def test_reject_invalid_reports():
    report = _report([_event(1, "a", MONDAY)], [_unit("a")])
    first, *rest = report.progress
    for invalid in (
        replace(report, rule_version="future"),
        replace(report, progress=(first, *report.progress)),
        replace(report, progress=tuple(rest)),
        replace(report, progress=(replace(first, count=0), *rest)),
        replace(report, progress=(replace(first, award=replace(first.award, tier="gold")), *rest)),
        replace(report, progress=(*report.progress[:-1], replace(rest[-1], award=first.award))),
    ):
        with pytest.raises(ValueError):
            project_progression(invalid)


def test_native_disclosure_and_normal_gallery_restriction():
    report = _report([], [_unit("a")])
    panel = render_demo_panel(report, fa=False)
    assert "<details open><summary>" in panel
    assert "0 / 500 XP" in panel and "1 / 6" in panel
    assert "not proficiency" in panel
    assert "اختیاری" in render_demo_panel(report, fa=True)
    with pytest.raises(ValueError, match="disposable demo"):
        m4_gallery.render_gallery(report, demo_xp=True)
    assert 'id="demo-progression"' not in m4_gallery.render_gallery(report)


def test_demo_opt_in_off_on_from_committed_history(workspace, monkeypatch):
    root = workspace
    monkeypatch.setattr(m4_pilot_v2, "_now", lambda: 100)
    monkeypatch.setattr(m4_gallery.time, "time", lambda: 100)
    answers = iter([":mental", ":reveal", "good", ":quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers, ":quit"))
    run = test_m4_demo._run
    assert run(root, "practice") == 0
    inputs = (
        root / "learner.db",
        root / "content.db",
        root / "catalog.json",
        root / "demo-workspace.json",
    )
    before = [path.read_bytes() for path in inputs]
    for extra in (("--xp",), (), ("--xp",)):
        previous = set(root.glob("gallery-*.html"))
        assert run(root, "gallery", *extra) == 0
        (path,) = set(root.glob("gallery-*.html")) - previous
        html = path.read_text(encoding="utf-8")
        assert ('id="demo-progression"' in html) == bool(extra)
        assert ("100 / 500 XP" in html) == bool(extra)
        assert html.count('class="card earned"') == 1
        assert html.count('class="card locked"') == 3
        assert test_m4_demo.LEARNER not in html
        assert "<script" not in html
        assert [path.read_bytes() for path in inputs] == before
