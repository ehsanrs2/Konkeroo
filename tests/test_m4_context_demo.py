import base64
import hashlib
from dataclasses import replace
from html.parser import HTMLParser

import pytest

from english_exam.m4_adventure_art import BRAND, MASCOT, WORDMARK, AdventureArt
from english_exam.m4_context_demo import JS, LESSONS, _highlight, main, render, validate


def test_original_lessons_and_spelling_changes():
    validate(LESSONS)
    assert len(LESSONS) == 5
    assert {lesson.morphology for lesson in LESSONS} == {"transparent", "no_affix", "opaque"}
    assert LESSONS[1].parts[1] == ("use", "Base", "استفاده کردن", "us")
    assert sum(lesson.transfer is not None for lesson in LESSONS) == 3


@pytest.mark.parametrize(
    "change",
    [
        {"study": "unpredictable"},
        {"study": "The predictable system works well."},
        {"study": "An unpredictable system is unpredictable."},
        {"study": LESSONS[0].practice},
        {"study": LESSONS[0].practice.replace(" ", "  ")},
        {"meaning": ""},
        {"parts": (("un-", "Prefix", "negative", "un"), ("dog", "Base", "dog", "dog"))},
        {"morphology": "opaque"},
        {"transfer": None},
        {"transfer": ("unpredictable", LESSONS[0].practice, "feedback")},
    ],
)
def test_rejects_invalid_lesson(change):
    with pytest.raises(ValueError):
        validate((replace(LESSONS[0], **change),))


def test_opaque_no_forced_segmentation():
    with pytest.raises(ValueError, match="force segmentation"):
        validate((replace(LESSONS[-1], parts=LESSONS[0].parts),))


def test_duplicate_targets():
    with pytest.raises(ValueError, match="Duplicate"):
        validate((LESSONS[0], LESSONS[0]))


def test_duplicate_transfer_target():
    with pytest.raises(ValueError, match="distinct unstudied"):
        validate((LESSONS[0], replace(LESSONS[1], transfer=LESSONS[0].transfer)))


def test_html_escapes_context():
    assert _highlight("The <sample> is robust & useful.", "robust") == (
        "The &lt;sample&gt; is <mark>robust</mark> &amp; useful."
    )


class Images(HTMLParser):
    def __init__(self):
        super().__init__()
        self.images = {}

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            data = dict(attrs)
            assert data["alt"] == ""
            assert data["aria-hidden"] == "true"
            prefix = "data:image/png;base64,"
            assert data["src"].startswith(prefix)
            raw = base64.b64decode(data["src"][len(prefix) :], validate=True)
            self.images[data["data-asset"]] = hashlib.sha256(raw).hexdigest()


def test_renderer_separates_study_recall_and_transfer():
    page = render()
    assert page == render()
    assert page.count('data-stage="study" hidden') == 5
    assert page.count('data-stage="practice" hidden') == 5
    assert page.count('data-stage="word-parts" hidden') == 3
    assert page.count('data-stage="transfer" hidden') == 3
    assert page.count('class="feedback" hidden') == 16
    digest = base64.b64encode(hashlib.sha256(JS.encode()).digest()).decode("ascii")
    assert f"script-src 'sha256-{digest}'" in page
    assert page.count("<script>") == 1
    assert f"<script>{JS}</script>" in page
    assert "connect-src 'none'" in page
    assert "Original demo examples" in page
    assert "localStorage" not in page and "sessionStorage" not in page
    parser = Images()
    parser.feed(page)
    records = AdventureArt().records
    assert parser.images == {key: records[key]["sha256"] for key in (BRAND, WORDMARK, MASCOT)}


def test_cli_exclusive_output(tmp_path):
    out = tmp_path / "demo.html"
    args = ["--output", str(out)]
    assert main(args) == 0
    before = out.read_bytes()
    assert main(args) == 1
    assert out.read_bytes() == before


def test_bad_assets_fail_without_output(tmp_path):
    (tmp_path / "manifest.json").write_text("{}", encoding="utf-8")
    out = tmp_path / "demo.html"
    assert main(["--assets-dir", str(tmp_path), "--output", str(out)]) == 1
    assert not out.exists()
