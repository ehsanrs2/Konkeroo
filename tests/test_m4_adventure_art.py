import base64
import hashlib
import json
from html.parser import HTMLParser

import pytest
import test_m4_gallery

from english_exam.m4_adventure_art import (
    ALLOWED,
    BADGES,
    DEFAULT_ROOT,
    MANIFEST_SHA256,
    AdventureArt,
)
from english_exam.m4_gallery import render_gallery
from english_exam.m4_xp_preview import main, render_preview

files = test_m4_gallery.files


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = {}

    def handle_starttag(self, tag, attrs):
        if tag != "img":
            return
        data = dict(attrs)
        assert data["alt"] == ""
        assert data["aria-hidden"] == "true"
        assert data["data-asset"] not in self.images
        prefix = "data:image/png;base64,"
        assert data["src"].startswith(prefix)
        raw = base64.b64decode(data["src"][len(prefix) :], validate=True)
        self.images[data["data-asset"]] = (
            hashlib.sha256(raw).hexdigest(),
            int(data["width"]),
            int(data["height"]),
        )


def test_entire_pinned_library_integrity():
    raw = (DEFAULT_ROOT / "manifest.json").read_bytes()
    assert hashlib.sha256(raw).hexdigest() == MANIFEST_SHA256
    manifest = json.loads(raw)
    assert len(manifest["files"]) == 110
    assert sum(item["path"].endswith(".png") for item in manifest["files"]) == 106
    for item in manifest["files"]:
        data = (DEFAULT_ROOT / item["path"]).read_bytes()
        assert len(data) == item["bytes"]
        assert hashlib.sha256(data).hexdigest() == item["sha256"]


def _check_embedded(html):
    parser = Images()
    parser.feed(html)
    records = AdventureArt().records
    for path, (digest, width, height) in parser.images.items():
        record = records[path]
        assert digest == record["sha256"]
        assert (width, height) == (record["width"], record["height"])
    assert "img-src data:" in html
    assert "<svg " not in html
    assert "<script" not in html
    return set(parser.images)


def test_real_gallery_uses_all_selected_original_images(files):
    report, _ = test_m4_gallery._seed(files)
    html = render_gallery(report)
    assert _check_embedded(html) == ALLOWED
    assert "Scientific evidence required" in html
    assert "XP" not in html.split("</style>", 1)[1].split("<main>", 1)[1].split("<img ", 1)[0]


def test_paired_previews_use_same_verified_art():
    with_xp = _check_embedded(render_preview(3))
    without_xp = _check_embedded(render_preview(3, show_xp=False))
    assert with_xp == without_xp
    assert len(with_xp) == 10
    assert set(BADGES.values()) & with_xp == {
        BADGES[name]
        for name in ("first_step", "steady_learner", "review_ranger", "comeback", "word_explorer")
    }


def test_invalid_manifest_and_asset_fail_closed(tmp_path):
    root = tmp_path / "assets"
    root.mkdir()
    manifest = root / "manifest.json"
    manifest.write_bytes(b"{}")
    with pytest.raises(ValueError, match="manifest hash"):
        AdventureArt(root)
    manifest.write_bytes((DEFAULT_ROOT / "manifest.json").read_bytes())
    art = AdventureArt(root)
    path = BADGES["first_step"]
    with pytest.raises(FileNotFoundError):
        art.image(path)
    target = root / path
    target.parent.mkdir(parents=True)
    target.write_bytes(b"not the supplied PNG")
    with pytest.raises(ValueError, match="artwork hash"):
        art.image(path)
    with pytest.raises(ValueError, match="Unknown Adventure artwork"):
        art.image("../outside.png")
    assert target.read_bytes() == b"not the supplied PNG"


def test_preview_missing_assets_do_not_create_output(tmp_path):
    output = tmp_path / "preview.html"
    assert main(["--assets-dir", str(tmp_path / "missing"), "--output", str(output)]) == 1
    assert not output.exists()


def test_gallery_missing_assets_do_not_create_output(files, tmp_path):
    test_m4_gallery._seed(files)
    output = tmp_path / "gallery.html"
    args = test_m4_gallery._args(files, output)
    assert test_m4_gallery.main(args + ["--assets-dir", str(tmp_path / "missing")]) == 1
    assert not output.exists()
