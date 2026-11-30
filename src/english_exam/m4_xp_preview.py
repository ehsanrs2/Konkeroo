"""Synthetic-only Adventure XP usability preview; no learner-store integration."""

import argparse
import os
from dataclasses import dataclass
from pathlib import Path

from english_exam.m4_adventure_art import BANNER, CSP, MASCOT, SHARED_CSS, WORLD, AdventureArt

PREVIEW_VERSION = "milestone-preview-v1"
MILESTONES = ("first_step", "steady_learner", "review_ranger", "comeback", "word_explorer")
XP_PER_MILESTONE = 100
MAX_XP = len(MILESTONES) * XP_PER_MILESTONE
_LABELS = (
    ("First Step", "گام نخست"),
    ("Steady Learner", "یادگیرنده پیوسته"),
    ("Review Ranger", "نگهبان مرور"),
    ("Comeback", "بازگشت"),
    ("Word Explorer", "کاشف واژه‌ها"),
)
_LEVELS = (
    ("Trailhead", "آغاز مسیر"),
    ("Scout", "پیشاهنگ"),
    ("Pathfinder", "راه‌یاب"),
    ("Voyager", "رهسپار"),
    ("Adventurer", "ماجراجو"),
    ("Expedition complete", "پایان سفر نخست"),
)


@dataclass(frozen=True)
class Preview:
    earned: tuple[str, ...]
    xp: int
    level: int


def simulate_milestones(hypothetical_ids: tuple[str, ...]) -> Preview:
    """Map fictional participation milestones to a finite cosmetic progression."""
    if any(item not in MILESTONES for item in hypothetical_ids):
        raise ValueError("Unknown preview milestone")
    earned = tuple(item for item in MILESTONES if item in hypothetical_ids)
    return Preview(earned, len(earned) * XP_PER_MILESTONE, len(earned) + 1)


_CSS = """
:root{color-scheme:dark;--bg:#080e2a;--panel:#171d46;--text:#f6f3ff;--gold:#ffda76;
--muted:#c3cbea;--line:#555582}
@media(prefers-color-scheme:light){:root{color-scheme:light;--bg:#edf0fa;--panel:#fff;
--text:#202944;--gold:#825100;--muted:#495477;--line:#9ba8d0}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--text);
font:16px/1.6 system-ui,Tahoma,Arial,sans-serif}
main{max-width:980px;margin:auto;padding:20px}h1,h2,p{margin:.4em 0}
.hero,.panel,li{border:1px solid var(--line);border-radius:18px;background:var(--panel);
padding:16px}.hero{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.mascot{width:125px;max-width:100%}.mascot svg{display:block;width:100%;height:auto}
.panel{margin-block:14px}h1,strong{color:var(--gold)}.muted{color:var(--muted)}
ul{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));
gap:10px}li{text-align:center}li svg{width:90px;max-width:100%;height:auto}
.pending svg{filter:grayscale(.85)}progress{width:100%;accent-color:#35b77c;height:18px}
"""


def render_preview(
    count: int, *, language: str = "en", show_xp: bool = True, assets_dir: Path | None = None
) -> str:
    """Render one fixed fictional scenario, with or without the candidate XP display."""
    if type(count) is not int or not 0 <= count <= len(MILESTONES):
        raise ValueError("Expected 0–5 hypothetical milestones")
    if language not in ("fa", "en"):
        raise ValueError("Unsupported preview language")
    fa = language == "fa"
    lang_index = int(fa)
    direction = "rtl" if fa else "ltr"
    preview = simulate_milestones(MILESTONES[:count])
    heading = "پیش‌نمایش مسیر ماجراجویی" if fa else "Adventure progression preview"
    notice = (
        "نمونه ساختگی برای آزمون کاربردپذیری؛ هیچ امتیاز واقعی ثبت نمی‌شود."
        if fa
        else "Fictional usability scenario; no real XP is awarded."
    )
    meaning = (
        "این سطح فقط نشان‌دهنده مشارکت است، نه مهارت زبان."
        if fa
        else "This level represents participation only, not language proficiency."
    )
    panel = ""
    if show_xp:
        label = "سطح ماجراجویی" if fa else "Adventure level"
        progress = "دستاوردهای مشارکتی" if fa else "Participation milestones"
        title = _LEVELS[preview.level - 1][lang_index]
        panel = (
            f'<section class="panel" id="xp-preview"><h2>{label}</h2>'
            f"<p><strong><bdi>{preview.level} / 6</bdi></strong> — {title}</p>"
            f"<p><bdi>{preview.xp} / {MAX_XP} XP</bdi></p>"
            f'<progress value="{count}" max="5" aria-label="{progress}"></progress>'
            f"<p>{meaning}</p></section>"
        )
    art = AdventureArt(assets_dir)
    cards = []
    for item, labels in zip(MILESTONES, _LABELS, strict=True):
        earned = item in preview.earned
        state = "earned" if earned else "pending"
        status = ("کسب‌شده" if fa else "Earned") if earned else ("در انتظار" if fa else "Pending")
        cards.append(
            f'<li class="{state}">{art.badge(item)}<p>{labels[lang_index]}</p><p>{status}</p></li>'
        )
    collection = "دستاوردها" if fa else "Achievements"
    return (
        f'<!doctype html><html lang="{language}" dir="{direction}"><head>'
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
        f"<title>Konkeroo — {heading}</title><style>{_CSS}{SHARED_CSS}</style></head>"
        f"<body>{art.image(WORLD, css_class='world-art')}<main><header>{art.brand()}</header>"
        f'<section class="hero">{art.image(BANNER, css_class="hero-banner")}'
        f'<div class="hero-copy"><h1>{heading}</h1><p>{notice}</p></div>'
        f'<div class="mascot">{art.image(MASCOT)}</div></section>{panel}'
        f'<section class="panel"><h2>{collection}</h2><ul>{"".join(cards)}</ul></section>'
        f'<footer class="muted">{PREVIEW_VERSION}</footer></main></body></html>'
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scenario", type=int, choices=range(6), default=3)
    parser.add_argument("--language", choices=("en", "fa"), default="en")
    parser.add_argument("--without-xp", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--assets-dir", type=Path)
    args = parser.parse_args(argv)
    try:
        html = render_preview(
            args.scenario,
            language=args.language,
            show_xp=not args.without_xp,
            assets_dir=args.assets_dir,
        )
        descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(html)
    except (OSError, ValueError):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
