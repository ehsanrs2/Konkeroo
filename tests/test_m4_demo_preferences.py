import os

import pytest
import test_m4_demo

from english_exam import m4_gallery, m4_pilot_v2
from english_exam.m4_demo_preferences import PREFERENCES_FILE, read_show_xp, save_show_xp

workspace = test_m4_demo.workspace
run = test_m4_demo._run


def test_default_and_explicit_changes(tmp_path):
    path = tmp_path / PREFERENCES_FILE
    assert read_show_xp(tmp_path) is False
    save_show_xp(tmp_path, False)
    assert not path.exists()
    save_show_xp(tmp_path, True)
    assert read_show_xp(tmp_path) is True
    assert path.read_bytes() == b'{"version":"demo-preferences-v1","show_xp":true}\n'
    save_show_xp(tmp_path, False)
    assert read_show_xp(tmp_path) is False
    assert path.read_bytes() == b'{"version":"demo-preferences-v1","show_xp":false}\n'
    assert list(tmp_path.iterdir()) == [path]
    with pytest.raises(TypeError):
        save_show_xp(tmp_path, 1)


@pytest.mark.parametrize(
    "raw",
    [
        b"",
        b"{}",
        b'{"version":"demo-preferences-v2","show_xp":true}\n',
        b'{"version":"demo-preferences-v1","show_xp":1}\n',
        b'{"version":"demo-preferences-v1","show_xp":true,"show_xp":false}\n',
        b"x" * 10000,
    ],
)
def test_invalid_settings_preserved(tmp_path, raw):
    path = tmp_path / PREFERENCES_FILE
    path.write_bytes(raw)
    with pytest.raises(ValueError):
        read_show_xp(tmp_path)
    with pytest.raises(ValueError):
        save_show_xp(tmp_path, True)
    assert path.read_bytes() == raw


def test_linked_or_directory_preferences_rejected(tmp_path):
    path = tmp_path / PREFERENCES_FILE
    path.mkdir()
    with pytest.raises(ValueError):
        read_show_xp(tmp_path)
    path.rmdir()
    target = tmp_path / "other.json"
    target.write_bytes(b'{"version":"demo-preferences-v1","show_xp":true}\n')
    os.link(target, path)
    with pytest.raises(ValueError):
        save_show_xp(tmp_path, False)
    assert target.read_bytes() == path.read_bytes()


def test_failed_replace_preserves_previous_preference(tmp_path, monkeypatch):
    save_show_xp(tmp_path, True)

    def fail(*_args):
        raise OSError("replacement failed")

    monkeypatch.setattr(os, "replace", fail)
    with pytest.raises(OSError):
        save_show_xp(tmp_path, False)
    assert read_show_xp(tmp_path) is True
    assert list(tmp_path.iterdir()) == [tmp_path / PREFERENCES_FILE]


def _export(root, *flags):
    previous = set(root.glob("gallery-*.html"))
    assert run(root, "gallery", *flags) == 0
    (path,) = set(root.glob("gallery-*.html")) - previous
    return path.read_text(encoding="utf-8")


def test_saved_preference_and_one_export_override(workspace, monkeypatch, capsys):
    root = workspace
    monkeypatch.setattr(m4_pilot_v2, "_now", lambda: 100)
    monkeypatch.setattr(m4_gallery.time, "time", lambda: 100)
    answers = iter([":mental", ":reveal", "good", ":quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers, ":quit"))
    assert run(root, "practice") == 0
    inputs = [
        root / name
        for name in ("learner.db", "content.db", "catalog.json", "demo-workspace.json")
    ]
    inputs.extend((root / "quests").iterdir())
    before = [path.read_bytes() for path in inputs]
    assert run(root, "settings") == 0
    assert "XP display: Off" in capsys.readouterr().out
    assert not (root / PREFERENCES_FILE).exists()
    assert run(root, "settings", "--xp") == 0
    assert "XP display: On" in capsys.readouterr().out
    for flags, visible in (((), True), (("--no-xp",), False), ((), True)):
        html = _export(root, *flags)
        assert ('id="demo-progression"' in html) == visible
        assert ("100 / 500 XP" in html) == visible
        assert html.count('class="card earned"') == 1
        assert html.count('class="card locked"') == 3
        assert read_show_xp(root) is True
    assert run(root, "settings", "--no-xp") == 0
    assert "XP display: Off" in capsys.readouterr().out
    assert 'id="demo-progression"' not in _export(root)
    assert 'id="demo-progression"' in _export(root, "--xp")
    assert read_show_xp(root) is False
    assert [path.read_bytes() for path in inputs] == before


def test_invalid_preference_does_not_block_explicit_off_or_practice(workspace, monkeypatch):
    path = workspace / PREFERENCES_FILE
    path.write_bytes(b"broken")
    before = set(workspace.glob("gallery-*.html"))
    assert run(workspace, "gallery") == 1
    assert set(workspace.glob("gallery-*.html")) == before
    assert run(workspace, "settings", "--no-xp") == 1
    assert 'id="demo-progression"' not in _export(workspace, "--no-xp")
    monkeypatch.setattr("builtins.input", lambda _: ":quit")
    assert run(workspace, "practice", "--without-quest") == 0
    assert path.read_bytes() == b"broken"
