import hashlib
import json

import test_m4_pilot_v2

from english_exam.m4_revision_smoke import main

files = test_m4_pilot_v2.files


def _args(files, previous):
    return [
        "--content",
        str(files[0]),
        "--content-sha256",
        files[1],
        "--previous",
        str(previous),
        "--previous-sha256",
        hashlib.sha256(previous.read_bytes()).hexdigest(),
        "--expanded",
        str(files[3]),
        "--expanded-sha256",
        files[4],
        "--review-sha256",
        test_m4_pilot_v2.R,
        "--audit-sha256",
        test_m4_pilot_v2.C,
    ]


def _previous(files):
    previous = files[3].with_name("previous.json")
    value = json.loads(files[3].read_bytes())
    value["records"] = value["records"][:1]
    previous.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")
    return previous


def test_private_revision_smoke_with_real_engine(files, capsys):
    previous = _previous(files)
    inputs = (files[0], previous, files[3])
    before = [path.read_bytes() for path in inputs]
    assert main(_args(files, previous)) == 0
    captured = capsys.readouterr()
    assert "Append-only additions: 1" in captured.out
    assert "4 events, 3 evidence rows, 2 completed V2 reviews" in captured.out
    assert "Historical unknown" in captured.out
    assert "Synthetic cue" not in captured.out
    assert "خوش" not in captured.out
    assert str(files[0]) not in captured.out
    assert not captured.err
    assert [path.read_bytes() for path in inputs] == before
    assert not files[2].exists()


def test_revision_smoke_rejects_nonextension(files, capsys):
    args = _args(files, files[3])
    assert main(args) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "Revision smoke failed" in captured.err
    assert not files[2].exists()


def test_revision_smoke_rejects_bad_pin(files, capsys):
    previous = _previous(files)
    args = _args(files, previous)
    args[args.index("--expanded-sha256") + 1] = "f" * 64
    assert main(args) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "Revision smoke failed" in captured.err
    assert str(files[0]) not in captured.err
    assert not files[2].exists()
