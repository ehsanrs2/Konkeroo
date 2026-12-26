import sqlite3

import pytest

from english_exam import m4_context_pilot as pilot
from english_exam.m4_context_catalog import ContextEntry
from english_exam.m4_events import UnitMetadata


@pytest.fixture
def cli(tmp_path, monkeypatch):
    metadata = UnitMetadata("a", "unit", "cluster", "vocabulary", 1, "MEANING_RECALL", "pin")
    lesson = {
        "target": "refill",
        "source_question_id": "question",
        "source_span": {"kind": "option"},
        "study": "Please refill the empty container.",
        "study_fa": "study translation",
        "meaning_fa": "study meaning",
        "morphology": None,
        "practice": "We must refill the tank tomorrow.",
        "practice_span": [8, 14],
        "practice_fa": "practice translation",
    }
    probe = {
        "sentence": "They may repaint the door.",
        "sentence_span": [9, 16],
        "meaning_fa": "probe meaning",
        "translation_fa": "probe translation",
        "explanation_fa": "probe explanation",
    }
    monkeypatch.setattr(
        pilot, "_load_entries", lambda _: (ContextEntry(metadata, lesson, {}, False, probe),)
    )
    for name in ("content", "bank", "followup", "transfer"):
        (tmp_path / name).touch()
    db = tmp_path / "context.db"
    pins = ("a" * 64, "b" * 64, "c" * 64, "d" * 64)
    args = [
        "--content",
        str(tmp_path / "content"),
        "--content-sha256",
        pins[0],
        "--bank",
        str(tmp_path / "bank"),
        "--bank-sha256",
        pins[1],
        "--followup",
        str(tmp_path / "followup"),
        "--followup-sha256",
        pins[2],
        "--transfer",
        str(tmp_path / "transfer"),
        "--transfer-sha256",
        pins[3],
        "--review-sha256",
        "review",
        "--audit-sha256",
        "audit",
        "--learner-id",
        "local",
        "--evidence-db",
        str(db),
    ]
    return args, db, pins


def test_context_cli_persists_both_activities_and_reopens(cli, monkeypatch, capsys):
    args, path, pins = cli
    inputs = iter((":study", ":reveal", "partial", ":transfer", ":reveal", "recalled"))

    def read(_):
        answer = next(inputs)
        rendered = capsys.readouterr().out
        if answer == ":study":
            assert "study meaning" not in rendered
        elif answer == ":reveal":
            assert "practice translation" not in rendered
            assert "probe meaning" not in rendered
            assert "[" in rendered
        return answer

    monkeypatch.setattr("builtins.input", read)
    assert pilot.main([*args, "--lesson", "1"]) == 0
    with sqlite3.connect(path) as con:
        assert con.execute(
            "SELECT activity, outcome, snapshot_sha256, bank_sha256, followup_sha256, "
            "probe_sha256 FROM context_review ORDER BY sequence"
        ).fetchall() == [
            ("recall", "partial", *pins[:3], ""),
            ("transfer", "recalled", *pins),
        ]
    capsys.readouterr()
    assert pilot.main(args) == 0
    output = capsys.readouterr().out
    assert "recall partial: 1" in output and "transfer recalled: 1" in output
    assert path.stat().st_mode & 0o777 == 0o600


def test_interrupted_transfer_preserves_completed_recall(cli, monkeypatch):
    args, path, _ = cli
    inputs = iter((":study", ":reveal", "missed", ":transfer", ":reveal"))

    def read(_):
        try:
            return next(inputs)
        except StopIteration:
            raise EOFError from None

    monkeypatch.setattr("builtins.input", read)
    assert pilot.main([*args, "--lesson", "1"]) == 0
    with sqlite3.connect(path) as con:
        assert con.execute("SELECT activity, outcome FROM context_review").fetchall() == [
            ("recall", "missed")
        ]


def test_rejects_other_database(cli):
    args, path, _ = cli
    with sqlite3.connect(path) as con:
        con.execute("CREATE TABLE learner_event (id)")
    path.chmod(0o600)
    before = path.read_bytes()
    assert pilot.main(args) == 1
    assert path.read_bytes() == before


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("يك كار؟", "Matches the provisional"),
        ("یک کار نیست", "Unassessed"),
        ("different", "Unassessed"),
    ],
)
def test_typed_preview_feedback_abstains_without_granting_credit(answer, expected):
    output = []
    commands = iter((answer, "partial"))
    assert (
        pilot._review_activity(
            "A task", [2, 6], "Meaning?", ("یک کار",), lambda _: next(commands), output.append
        )
        == "partial"
    )
    assert expected in output[-2]
    assert output[-1] == "یک کار"


def test_preview_manifest_rejects_rebinding_and_resource_changes(tmp_path, monkeypatch):
    import hashlib

    from english_exam import m4_context_catalog as catalog

    monkeypatch.setattr(
        catalog,
        "RESOURCES",
        {k: (k, hashlib.sha256(b"{}").hexdigest()) for k in ("bank", "followup", "transfer")},
    )
    for name in catalog.RESOURCES:
        (tmp_path / name).write_bytes(b"{}")
    monkeypatch.setattr(catalog, "bind_context_catalog", lambda *a, **kw: ())
    expected = catalog.preview_manifest(())
    assert catalog.load_previews(tmp_path, "snapshot", (), expected) == ()
    expected["policy"] = "scheduled"
    with pytest.raises(ValueError, match="binding"):
        catalog.load_previews(tmp_path, "snapshot", (), expected)
    (tmp_path / "transfer").write_bytes(b"changed")
    with pytest.raises(ValueError, match="resource"):
        catalog.load_previews(tmp_path, "snapshot", (), None)
