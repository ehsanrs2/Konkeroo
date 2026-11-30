import json

import pytest

from english_exam import m4_gallery, m4_pilot_v2
from english_exam.m4_demo import AUDIT, LEARNER, MARKER, REVIEW, main
from english_exam.m4_evidence import EvidenceEventStore


def _run(root, action, *extra):
    return main([action, "--workspace", str(root), *extra])


def _store(root):
    pins = json.loads((root / MARKER).read_text(encoding="utf-8"))
    return EvidenceEventStore(
        root / "content.db",
        pins["content_sha256"],
        root / "learner.db",
        root / "catalog.json",
        pins["catalog_sha256"],
    )


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "demo with spaces"
    assert _run(root, "init") == 0
    return root


def test_init_is_synthetic_and_non_overwriting(workspace):
    root = workspace
    assert (root / "gallery-initial.html").is_file()
    assert "Fictional usability scenario" in (root / "with-xp.html").read_text(encoding="utf-8")
    assert 'id="xp-preview"' not in (root / "without-xp.html").read_text(encoding="utf-8")
    assert 'id="xp-preview"' not in (root / "gallery-initial.html").read_text(encoding="utf-8")
    store = _store(root)
    try:
        assert store.history(LEARNER) == ()
        catalog = store.adaptive_catalog(REVIEW, AUDIT)
        assert len(catalog) == 5
        assert all(unit.unit_id != "blocked" for unit in catalog)
    finally:
        store.close()
    before = (root / MARKER).read_bytes()
    assert _run(root, "init") == 1
    assert (root / MARKER).read_bytes() == before


def test_actual_practice_resume_and_gallery(workspace, monkeypatch, capsys):
    root = workspace
    monkeypatch.setattr(m4_pilot_v2, "_now", lambda: 100)
    monkeypatch.setattr(m4_gallery.time, "time", lambda: 100)
    answers = iter(["unrecognized answer", ":choices", "2", "again", ":quit"])
    monkeypatch.setattr("builtins.input", lambda _: next(answers, ":quit"))
    assert _run(root, "practice") == 0
    assert "Daily quest (Optional exploration): 1/3" in capsys.readouterr().out
    plan = next((root / "quests").iterdir())
    before = plan.read_bytes()
    monkeypatch.setattr("builtins.input", lambda _: ":quit")
    assert _run(root, "practice", "--quest-limit", "10") == 0
    assert plan.read_bytes() == before
    store = _store(root)
    try:
        evidence = store.evidence_history(LEARNER)
        assert len(evidence) == 1
        assert evidence[0].evidence.typed_match == "unknown"
        assert evidence[0].evidence.choice_outcome == "correct"
    finally:
        store.close()
    source = (root / "learner.db").read_bytes()
    assert _run(root, "gallery") == 0
    html = next(root.glob("gallery-2*.html")).read_text(encoding="utf-8")
    assert 'id="daily-quest"' in html
    assert "<bdi>1 / 3</bdi>" in html
    assert LEARNER not in html and "unrecognized answer" not in html
    assert (root / "learner.db").read_bytes() == source


def test_opt_out_and_fresh_gallery(workspace, monkeypatch):
    root = workspace
    monkeypatch.setattr("builtins.input", lambda _: ":quit")
    assert _run(root, "practice", "--without-quest") == 0
    assert list((root / "quests").iterdir()) == []
    assert _run(root, "gallery", "--no-weekly-goal") == 0
    assert _run(root, "gallery", "--no-weekly-goal") == 0
    reports = list(root.glob("gallery-2*.html"))
    assert len(reports) == 2
    for report in reports:
        html = report.read_text(encoding="utf-8")
        assert "Goal off" in html
        assert 'id="daily-quest"' not in html


def test_altered_inputs_and_incomplete_workspace_fail(workspace, tmp_path):
    root = workspace
    learner = root / "learner.db"
    before = learner.read_bytes()
    (root / "catalog.json").write_text("{}", encoding="utf-8")
    assert _run(root, "practice") == 1
    assert _run(root, "gallery") == 1
    assert learner.read_bytes() == before
    assert _run(tmp_path / "missing", "practice") == 1
    assert not (tmp_path / "missing").exists()


def test_missing_art_leaves_no_ready_marker(tmp_path):
    root = tmp_path / "incomplete"
    assert _run(root, "init", "--assets-dir", str(tmp_path / "missing")) == 1
    assert not (root / MARKER).exists()
    assert _run(root, "practice") == 1
