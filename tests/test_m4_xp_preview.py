import pytest

from english_exam.m4_xp_preview import MILESTONES, main, render_preview, simulate_milestones


@pytest.mark.parametrize("count", range(6))
def test_finite_candidate_levels(count):
    result = simulate_milestones(MILESTONES[:count])
    assert result.xp == count * 100
    assert result.level == count + 1
    assert result.earned == MILESTONES[:count]


def test_no_repeat_credit_or_order_effect():
    assert simulate_milestones(MILESTONES * 10) == simulate_milestones(MILESTONES)
    assert simulate_milestones(tuple(reversed(MILESTONES))) == simulate_milestones(MILESTONES)


@pytest.mark.parametrize("item", ["memory_keeper", "context_detective", "exam_ready", "unknown"])
def test_scientific_and_unknown_milestones_excluded(item):
    with pytest.raises(ValueError, match="Unknown preview milestone"):
        simulate_milestones((item,))


@pytest.mark.parametrize("language", ["en", "fa"])
def test_paired_offline_preview_has_same_achievements(language):
    with_xp = render_preview(3, language=language)
    without = render_preview(3, language=language, show_xp=False)
    assert 'id="xp-preview"' in with_xp
    assert 'id="xp-preview"' not in without
    assert "300 / 500 XP" in with_xp
    assert "300 / 500 XP" not in without
    assert with_xp.split("<ul>")[1] == without.split("<ul>")[1]
    for html in (with_xp, without):
        assert html.count('class="earned"') == 3
        assert html.count('class="pending"') == 2
        assert html.count("<img ") == 10
        assert "<svg " not in html
        assert "img-src data:" in html
        assert "default-src 'none'" in html
        assert "<script" not in html and "<link" not in html


@pytest.mark.parametrize("count", [-1, 6, True, 2.5])
def test_bad_scenario_rejected(count):
    with pytest.raises(ValueError, match="hypothetical milestones"):
        render_preview(count)


def test_cli_exclusive_output(tmp_path):
    output = tmp_path / "preview.html"
    assert main(["--output", str(output), "--scenario", "5"]) == 0
    before = output.read_bytes()
    assert b'lang="en" dir="ltr"' in before
    assert b"500 / 500 XP" in before
    assert main(["--output", str(output), "--without-xp"]) == 1
    assert output.read_bytes() == before


def test_preview_default_language_is_english():
    assert render_preview(3) == render_preview(3, language="en")
