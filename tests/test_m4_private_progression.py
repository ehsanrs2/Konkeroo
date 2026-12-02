import pytest
import test_m4_gallery

from english_exam.m4_gallery import main, render_gallery

files = test_m4_gallery.files


@pytest.mark.parametrize("language", ["en", "fa"])
def test_private_progression_is_opt_in_and_uses_existing_report(files, language):
    report, _ = test_m4_gallery._seed(files)
    off = render_gallery(report, language=language)
    on = render_gallery(report, language=language, show_xp=True)
    assert 'id="participation-progression"' not in off
    assert 'id="participation-progression"' in on
    assert 'id="demo-progression"' not in on
    assert "100 / 500 XP" in on
    assert "100 / 500 XP" not in off
    assert "<details open><summary>" in on
    for html in (on, off):
        assert html.count('class="card earned"') == 1
        assert html.count('class="card locked"') == 3
        assert html.count("<img ") == 16
        for secret in (
            test_m4_gallery.LEARNER,
            test_m4_gallery.EVENT,
            "private raw response",
            files[1],
            str(files[2]),
        ):
            assert secret not in html
        assert "<script" not in html
        assert "default-src 'none'" in html
    assert render_gallery(report, language=language, show_xp=False) == off


def test_private_gallery_export_on_off_on_preserves_inputs(files, tmp_path):
    test_m4_gallery._seed(files)
    inputs = (files[0], files[2], files[3])
    before = [path.read_bytes() for path in inputs]
    for index, flags in enumerate((("--xp",), (), ("--no-xp",), ("--xp",))):
        output = tmp_path / f"gallery-{index}.html"
        assert main(test_m4_gallery._args(files, output) + list(flags)) == 0
        html = output.read_text(encoding="utf-8")
        assert ('id="participation-progression"' in html) == (flags == ("--xp",))
        assert ("100 / 500 XP" in html) == (flags == ("--xp",))
        assert html.count('class="card earned"') == 1
        assert html.count('class="card locked"') == 3
        assert [path.read_bytes() for path in inputs] == before
    saved = output.read_bytes()
    assert main(test_m4_gallery._args(files, output) + ["--no-xp"]) == 1
    assert output.read_bytes() == saved


def test_private_xp_isolated_by_learner_and_validates_pins(files, tmp_path):
    test_m4_gallery._seed(files)
    output = tmp_path / "other.html"
    args = test_m4_gallery._args(files, output) + ["--xp"]
    args[args.index("--learner-id") + 1] = "other-learner"
    assert main(args) == 0
    html = output.read_text(encoding="utf-8")
    assert "0 / 500 XP" in html
    assert 'class="card earned"' not in html
    assert "other-learner" not in html
    bad_output = tmp_path / "bad.html"
    args = test_m4_gallery._args(files, bad_output) + ["--xp"]
    args[args.index("--catalog-sha256") + 1] = "f" * 64
    before = files[2].read_bytes()
    assert main(args) == 1
    assert not bad_output.exists()
    assert files[2].read_bytes() == before


def test_conflicting_xp_options_rejected(files, tmp_path):
    output = tmp_path / "conflict.html"
    with pytest.raises(SystemExit) as exc:
        main(test_m4_gallery._args(files, output) + ["--xp", "--no-xp"])
    assert exc.value.code == 2
    assert not output.exists()
