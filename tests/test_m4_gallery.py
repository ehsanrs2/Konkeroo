import hashlib
import sqlite3
from xml.etree import ElementTree

import pytest
import test_m4_pilot_v2

from english_exam import m4_gallery, m4_pilot_v2
from english_exam.m4_achievements import DayPolicy, ZoneChange, evaluate_participation
from english_exam.m4_badge_art import badge_svg, mascot_svg
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_gallery import main, render_gallery

files = test_m4_pilot_v2.files
A, R, C = test_m4_pilot_v2.A, test_m4_pilot_v2.R, test_m4_pilot_v2.C
LEARNER = "private-learner-identifier"
EVENT = "private-event-identifier"
POLICY = DayPolicy((ZoneChange(0, "UTC"),))


def _report(store, target=5):
    return evaluate_participation(
        store, LEARNER, POLICY, 100, review_sha256=R, audit_sha256=C, weekly_target=target
    )


def _seed(args):
    store = EvidenceEventStore(*args)
    try:
        session = store.begin_retrieval(LEARNER, EVENT, A, "a")
        session.attempt("typed", "private raw response")
        session.reveal()
        session.complete("again", 100)
        return _report(store), _report(store, None)
    finally:
        store.close()


def _args(args, output):
    return [
        "--content",
        str(args[0]),
        "--content-sha256",
        args[1],
        "--learner-db",
        str(args[2]),
        "--learner-id",
        LEARNER,
        "--catalog",
        str(args[3]),
        "--catalog-sha256",
        args[4],
        "--review-sha256",
        R,
        "--audit-sha256",
        C,
        "--zone",
        "0=UTC",
        "--output",
        str(output),
    ]


@pytest.mark.parametrize("language", ["en", "fa"])
def test_render_actual_report_status_and_privacy(files, language):
    report, _ = _seed(files)
    html = render_gallery(report, language=language)
    direction = "rtl" if language == "fa" else "ltr"
    assert f'lang="{language}" dir="{direction}"' in html
    assert html.count('class="card earned"') == 1
    assert html.count('class="card pending"') == 4
    assert html.count('class="card locked"') == 3
    assert html.count("<progress ") == 6
    assert html.count("<img ") == 16
    assert "<svg " not in html
    assert "img-src data:" in html
    assert "<bdi>1 / 5</bdi>" in html
    assert "1970-01-01" in html
    for secret in (LEARNER, EVENT, "private raw response", files[1], str(files[2])):
        assert secret not in html
    assert "default-src 'none'" in html
    assert "<script" not in html
    assert "<link" not in html
    assert "<iframe" not in html


def test_goal_off_and_locked_no_progress(files):
    _, off = _seed(files)
    html = render_gallery(off, language="en")
    assert "Goal off" in html
    assert html.count("<progress ") == 5
    assert "Scientific evidence required" in html
    locked = html.split('<li class="card locked">')[1:]
    assert len(locked) == 3
    assert all("<progress " not in card for card in locked)
    with pytest.raises(ValueError, match="Unsupported gallery language"):
        render_gallery(off, language="unknown")


def test_all_eight_svg_assets_distinct_and_self_contained(files):
    report, _ = _seed(files)
    assets = [badge_svg(item.rule_id) for item in report.progress]
    assert len(set(assets)) == 8
    for asset in assets:
        root = ElementTree.fromstring(asset)
        assert root.tag == "{http://www.w3.org/2000/svg}svg"
        assert root.attrib["viewBox"] == "0 0 128 144"
        assert root.attrib["aria-hidden"] == "true"
        assert not any("href" in k for child in root.iter() for k in child.attrib)
        assert all(
            child.tag.split("}")[-1]
            in {
                "svg",
                "g",
                "path",
                "circle",
                "ellipse",
                "defs",
                "linearGradient",
                "radialGradient",
                "stop",
            }
            for child in root.iter()
        )


def test_cli_preserves_input_bytes_and_rejects_overwrite(files, tmp_path):
    _seed(files)
    inputs = (files[0], files[2], files[3])
    before = [hashlib.sha256(path.read_bytes()).digest() for path in inputs]
    output = tmp_path / "gallery.html"
    assert main(_args(files, output)) == 0
    assert 'lang="en" dir="ltr"' in output.read_text(encoding="utf-8")
    assert "Earned" in output.read_text(encoding="utf-8")
    saved = output.read_bytes()
    assert main(_args(files, output)) == 1
    assert output.read_bytes() == saved
    for path in inputs:
        assert main(_args(files, path)) == 1
    assert [hashlib.sha256(path.read_bytes()).digest() for path in inputs] == before


def test_missing_or_old_learner_file_not_created_or_migrated(files, tmp_path):
    output = tmp_path / "gallery.html"
    assert main(_args(files, output)) == 1
    assert not files[2].exists()
    con = sqlite3.connect(files[2])
    con.execute("PRAGMA user_version=1")
    con.close()
    before = files[2].read_bytes()
    assert main(_args(files, output)) == 1
    assert files[2].read_bytes() == before
    assert not output.exists()


def test_invalid_pins_zone_and_sidecar_do_not_create_output(files, tmp_path):
    _seed(files)
    output = tmp_path / "gallery.html"
    args = _args(files, output)
    bad = args.copy()
    bad[bad.index("--catalog-sha256") + 1] = "f" * 64
    assert main(bad) == 1
    bad = args.copy()
    bad[bad.index("--zone") + 1] = "0=Invalid/Zone"
    assert main(bad) == 1
    files[2].with_name(files[2].name + "-wal").touch()
    assert main(args) == 1
    assert not output.exists()


def test_adventure_mascot_is_decorative_and_offline():
    root = ElementTree.fromstring(mascot_svg())
    assert root.attrib["aria-hidden"] == "true"
    assert not any("href" in key for node in root.iter() for key in node.attrib)


def test_pilot_and_gallery_share_retained_plan(files, tmp_path, monkeypatch, capsys):
    directory = tmp_path / "quests"
    directory.mkdir(mode=0o700)
    output = tmp_path / "gallery.html"
    common = _args(files, output)
    pilot_args = common[: common.index("--output")]
    pilot_args += ["--quest-dir", str(directory), "--quest-limit", "2", "--new-limit", "1"]
    monkeypatch.setattr(m4_pilot_v2, "_now", lambda: 100)
    answers = iter([":mental", ":reveal", "again"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers, ":quit"))
    assert m4_pilot_v2.main(pilot_args) == 0
    printed = capsys.readouterr().out
    assert "Daily quest (Optional exploration): 0/2" in printed
    assert "Daily quest (Optional exploration): 1/2" in printed
    plan_file = next(directory.iterdir())
    before = plan_file.read_bytes(), files[2].read_bytes()
    monkeypatch.setattr(m4_gallery.time, "time", lambda: 100)
    assert main(common + ["--quest-dir", str(directory), "--language", "en"]) == 0
    html = output.read_text(encoding="utf-8")
    assert 'id="daily-quest"' in html
    assert "Discovery Quest (optional)" in html
    assert "<bdi>1 / 2</bdi>" in html
    assert LEARNER not in html
    assert (plan_file.read_bytes(), files[2].read_bytes()) == before
    monkeypatch.setattr("builtins.input", lambda _: ":quit")
    assert m4_pilot_v2.main(pilot_args) == 0
    assert plan_file.read_bytes() == before[0]


def test_gallery_does_not_start_missing_quest(files, tmp_path, monkeypatch):
    _seed(files)
    directory = tmp_path / "quests"
    directory.mkdir(mode=0o700)
    output = tmp_path / "gallery.html"
    monkeypatch.setattr(m4_gallery.time, "time", lambda: 100)
    assert main(_args(files, output) + ["--quest-dir", str(directory)]) == 0
    assert 'id="daily-quest"' not in output.read_text(encoding="utf-8")
    assert list(directory.iterdir()) == []


def test_gallery_default_language_is_english(files):
    report, _ = _seed(files)
    assert render_gallery(report) == render_gallery(report, language="en")
