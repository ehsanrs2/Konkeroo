import hashlib
import json

import pytest
import test_m4_demo

from english_exam.m4_rubric_audit import main

workspace = test_m4_demo.workspace


def _digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _write(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False), encoding="utf-8")


def _prepare(root):
    content = root / "content.db"
    expanded = root / "catalog.json"
    previous = root / "previous.json"
    value = json.loads(expanded.read_bytes())
    value["records"] = value["records"][:1]
    _write(previous, value)
    return content, previous, expanded


def _args(paths):
    result = []
    for name, path in zip(("content", "previous", "expanded"), paths, strict=True):
        result.extend((f"--{name}", str(path), f"--{name}-sha256", _digest(path)))
    return result


def test_audit_actual_pinned_extension_without_writes(workspace, capsys):
    paths = _prepare(workspace)
    inputs = (*paths, workspace / "learner.db")
    before = [path.read_bytes() for path in inputs]
    capsys.readouterr()
    assert main(_args(paths)) == 0
    captured = capsys.readouterr()
    assert "previous=1, expanded=2, added=1" in captured.out
    assert "Structural validation only" in captured.out
    assert str(workspace) not in captured.out
    assert not captured.err
    assert [path.read_bytes() for path in inputs] == before


@pytest.mark.parametrize("case", ["changed", "removed", "bad-pin"])
def test_audit_rejects_invalid_revision_without_exposing_content(workspace, capsys, case):
    paths = _prepare(workspace)
    content, previous, expanded = paths
    value = json.loads(expanded.read_bytes())
    if case == "changed":
        value["records"][0]["review_note"] = "Private modified review note"
        _write(expanded, value)
    elif case == "removed":
        value["records"] = value["records"][1:]
        _write(expanded, value)
    args = _args(paths)
    if case == "bad-pin":
        args[args.index("--expanded-sha256") + 1] = "f" * 64
    inputs = (content, previous, expanded, workspace / "learner.db")
    before = [path.read_bytes() for path in inputs]
    capsys.readouterr()
    assert main(args) == 1
    captured = capsys.readouterr()
    assert not captured.out
    assert "Rubric audit failed" in captured.err
    assert "Private modified review note" not in captured.err
    assert str(workspace) not in captured.err
    assert [path.read_bytes() for path in inputs] == before
