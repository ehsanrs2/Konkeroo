import hashlib
import json
import zipfile

import pytest

from english_exam import private_artifact_layout as layout


@pytest.fixture
def paths(tmp_path, monkeypatch):
    root, downloads = tmp_path / "private", tmp_path / "downloads"
    root.mkdir()
    downloads.mkdir()
    data = b"original corpus"
    pin = hashlib.sha256(data).hexdigest()
    monkeypatch.setattr(
        layout,
        "ARTIFACTS",
        (
            ("corpus", "content.sqlite3", pin),
            ("contextual", "missing.json", pin),
            ("evaluation", "report.json", None),
        ),
    )
    (root / "content.sqlite3").write_bytes(data)
    (downloads / "report.json").write_bytes(b"report")
    (root / "learner.sqlite3").write_bytes(b"untouched")
    return root, downloads


def test_plan_has_no_writes(paths):
    root, downloads = paths
    result = layout.organize(root, downloads)
    assert [row["status"] for row in result["entries"]] == ["WOULD_COPY", "MISSING", "WOULD_COPY"]
    assert not (root / "corpus").exists()


def test_copy_and_backup_preserve_originals(paths):
    root, downloads = paths
    report = layout.organize(root, downloads, apply=True, label="first", backup=True)
    assert [row["status"] for row in report["entries"]] == ["COPIED", "MISSING", "COPIED"]
    assert (root / "corpus/content.sqlite3").read_bytes() == (root / "content.sqlite3").read_bytes()
    assert (root / "learner.sqlite3").read_bytes() == b"untouched"
    assert (downloads / "report.json").read_bytes() == b"report"
    assert report["entries"][2]["expected_sha256"] is None
    with zipfile.ZipFile(root / "backups/layout-first.zip") as archive:
        assert archive.testzip() is None
        assert set(archive.namelist()) == {
            "corpus/content.sqlite3",
            "evaluation/report.json",
            "manifests/layout-first.json",
        }
        assert json.loads(archive.read("manifests/layout-first.json")) == report
    second = layout.organize(root, downloads, apply=True, label="second")
    assert second["entries"][0]["status"] == "PRESENT"
    with pytest.raises(FileExistsError):
        layout.organize(root, downloads, apply=True, label="first")


def test_conflicting_duplicates_are_not_copied(paths):
    root, downloads = paths
    (downloads / "content.sqlite3").write_bytes(b"different")
    report = layout.organize(root, downloads, apply=True, label="conflict")
    assert report["entries"][0]["status"] == "CONFLICT"
    assert not (root / "corpus/content.sqlite3").exists()


def test_wrong_pin_is_not_copied(paths):
    root, downloads = paths
    (root / "content.sqlite3").write_bytes(b"wrong")
    report = layout.organize(root, downloads, apply=True, label="wrong")
    assert report["entries"][0]["status"] == "PIN_MISMATCH"
    assert not (root / "corpus/content.sqlite3").exists()


def test_symlink_and_repo_root_rejected(paths):
    root, downloads = paths
    (root / "corpus").symlink_to(downloads, target_is_directory=True)
    with pytest.raises(ValueError, match="Unsafe layout"):
        layout.organize(root, downloads)
    (root / "corpus").unlink()
    (root / ".git").mkdir()
    with pytest.raises(ValueError, match="outside Git"):
        layout.organize(root, downloads)


def test_cli_requires_explicit_apply_for_backup(paths):
    root, downloads = paths
    args = ["--root", str(root), "--downloads", str(downloads)]
    assert layout.main(args) == 0
    assert layout.main([*args, "--backup"]) == 1
    assert layout.main([*args, "--apply", "--label", "../bad"]) == 1
