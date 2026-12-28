import os

from english_exam.m4_core_pipeline import _write_or_reuse


def test_versioned_private_outputs_reuse_exact_bytes_and_never_overwrite(tmp_path):
    base = tmp_path / "packet-v1.json"
    first, state = _write_or_reuse(base, b"first")
    assert first == base and state == "created"
    assert os.stat(first).st_mode & 0o777 == 0o600
    same, state = _write_or_reuse(base, b"first")
    assert same == base and state == "reused"
    second, state = _write_or_reuse(base, b"changed")
    assert second.name == "packet-v1-r2.json" and state == "created"
    assert base.read_bytes() == b"first"
    assert second.read_bytes() == b"changed"
