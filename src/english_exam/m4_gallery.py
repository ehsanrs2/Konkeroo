"""Render an optional offline achievement gallery from a real participation report."""

import argparse
import os
import sqlite3
import sys
import time
from contextlib import closing
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory

from english_exam.m4_achievements import (
    DayPolicy,
    ParticipationReport,
    ZoneChange,
    evaluate_participation,
)
from english_exam.m4_adventure_art import (
    ART_VERSION,
    BANNER,
    CALENDAR,
    CSP,
    GALLERY_CSS,
    MASCOT,
    PROFILE,
    SHARED_CSS,
    TROPHY,
    WORLD,
    AdventureArt,
)
from english_exam.m4_evidence import EvidenceEventStore
from english_exam.m4_personal_best import PersonalBestReport, evaluate_personal_best
from english_exam.m4_progression import render_demo_panel, render_progression_panel
from english_exam.m4_quest_plans import retained_daily_plan
from english_exam.m4_quests import QuestProgress, evaluate_from_store

# English title, Persian title, English criterion, Persian criterion.
_LABELS = {
    "first_step": (
        "First Step",
        "گام نخست",
        "Complete your first eligible practice.",
        "اولین تمرین مجاز را تکمیل کنید.",
    ),
    "steady_learner": (
        "Steady Learner",
        "یادگیرنده پیوسته",
        "Practice on 5 distinct dates within 7 days.",
        "در ۵ روز متفاوت از یک بازه ۷ روزه تمرین کنید.",
    ),
    "review_ranger": (
        "Review Ranger",
        "نگهبان مرور",
        "Complete 25 credited due reviews (one per cluster per day, at least 24h apart).",
        "۲۵ مرور سررسیدشده معتبر؛ هر خوشه یک‌بار در روز و با فاصله حداقل ۲۴ ساعت.",
    ),
    "comeback": (
        "Comeback",
        "بازگشت",
        "Complete a due review after a gap of at least 7 elapsed days.",
        "پس از دست‌کم ۷ روز وقفه، یک مرور سررسیدشده را تکمیل کنید.",
    ),
    "word_explorer": (
        "Word Explorer",
        "کاوشگر واژگان",
        "Practice 25 distinct eligible vocabulary clusters.",
        "۲۵ خوشه متمایز و مجاز واژگان را تمرین کنید.",
    ),
    "memory_keeper": (
        "Memory Keeper",
        "نگهبان حافظه",
        "Validated delayed recall and exposure ledger required.",
        "نیازمند یادآوری تأخیری معتبر و دفتر ثبت مواجهه‌ها.",
    ),
    "context_detective": (
        "Context Detective",
        "کارآگاه متن",
        "Independently scored fresh reading tasks required.",
        "نیازمند تمرین جدید درک مطلب با ارزیابی مستقل.",
    ),
    "exam_ready": (
        "Exam Ready",
        "آمادگی آزمون",
        "Held-out exam-style evaluation required.",
        "نیازمند ارزیابی با سؤال‌های جدید آزمون.",
    ),
}

_COPY = {
    "en": (
        "Your Achievement Gallery",
        "Participation, not mastery",
        "Weekly goal",
        "days practiced",
        "Goal off",
        "Goal reached",
        "Rest days are welcome.",
        "Earned",
        "In progress",
        "Locked",
        "Earned on",
        "Evidence type: committed practice",
        "Local only · Provisional criteria",
        "Scientific evidence required",
        "As of",
        "Participation collection",
    ),
    "fa": (
        "گالری دستاوردهای شما",
        "مشارکت، نه اثبات تسلط",
        "هدف هفتگی",
        "روز تمرین‌شده",
        "هدف غیرفعال",
        "هدف محقق شد",
        "روزهای استراحت مجازند.",
        "کسب‌شده",
        "در حال پیشرفت",
        "قفل‌شده",
        "تاریخ کسب",
        "نوع شواهد: تمرین ثبت‌شده",
        "محلی · معیارهای موقت",
        "نیازمند شواهد علمی",
        "تا تاریخ",
        "مجموعه مشارکت",
    ),
}

_CSS = """
:root{color-scheme:dark;--bg:#080e2a;--panel:#171d46;--ink:#f6f3ff;--muted:#c3cbea;
--line:#555582;--gold:#ffda76;--accent:#70efb2;--track:#303b68}
@media(prefers-color-scheme:light){:root{color-scheme:light;--bg:#edf0fb;--panel:#fff;
--ink:#20294a;--muted:#495477;--line:#9ba8d0;--gold:#825000;--accent:#126745;--track:#dbe1f4}}
*{box-sizing:border-box}body{margin:0;color:var(--ink);font:16px/1.6 system-ui,Tahoma,Arial,sans-serif;
background:radial-gradient(ellipse at 85% 0%,#554b9666,transparent 45%),
radial-gradient(ellipse at 0% 85%,#375bad55,transparent 40%),var(--bg)}
main{max-width:1440px;margin:auto;padding:28px 24px}header{display:flex;align-items:center;
justify-content:space-between;gap:16px;flex-wrap:wrap;margin-bottom:20px}
.brand{font-size:clamp(1.7rem,4vw,2.4rem);font-weight:900;letter-spacing:-.04em;color:var(--gold)}
.brand b{color:var(--ink)}.nav{border:1px solid var(--line);border-radius:24px;padding:8px 20px;
color:var(--gold);font-weight:750;background:var(--panel)}
.hero{position:relative;isolation:isolate;overflow:hidden;min-height:180px;border:1px solid #aa86ed;
border-radius:24px;padding:28px clamp(18px,4vw,50px);display:flex;align-items:center;gap:22px;
color:#fff7d9;background:linear-gradient(115deg,#161947 10%,#35255b 55%,#8561bd);margin-bottom:20px}
.hero:before{content:"";position:absolute;inset:0;z-index:-1;background:
radial-gradient(circle at 85% 28%,#ffd992 0 2%,transparent 3%),
radial-gradient(circle at 85% 28%,#ce8bf5 0 12%,transparent 35%)}
.hero:after{content:"";position:absolute;inset:0;z-index:-1;opacity:.65;background:#0d1742;
clip-path:polygon(0 95%,12% 65%,23% 89%,40% 58%,51% 85%,67% 48%,73% 76%,86% 37%,100% 75%,100% 100%,0 100%)}
.hero .emblem{font-size:clamp(3rem,8vw,5rem);filter:drop-shadow(0 0 12px #ffc14c88)}
.hero .mascot{margin-inline-start:auto;flex:0 1 235px;min-width:100px}.mascot svg{display:block;width:100%;height:auto}
@media(max-width:600px){.hero .mascot{flex-basis:100px;min-width:65px}.hero .emblem{display:none}}
h1{font-size:clamp(1.6rem,3vw,2.5rem);margin:0;line-height:1.2;color:#ffe098}
h2{font-size:1.25rem;margin:0 0 12px}p{margin:.4em 0}.muted{color:var(--muted)}
.layout{display:grid;grid-template-columns:minmax(0,1fr) minmax(230px,290px);gap:20px;align-items:start}
.panel,.goal,.card{background:var(--panel);border:1px solid var(--line);border-radius:18px;padding:16px}
.panel{margin-bottom:20px}.goal strong{font-size:2rem;color:var(--gold)}
progress{display:block;width:100%;height:10px;accent-color:var(--accent);margin:10px 0;
border:0;border-radius:20px;overflow:hidden;background:var(--track)}
progress::-webkit-progress-bar{background:var(--track)}progress::-webkit-progress-value{background:var(--accent)}
progress::-moz-progress-bar{background:var(--accent)}
.gallery{list-style:none;padding:0;display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px;margin:0}
.card{display:flex;flex-direction:column;align-items:center;text-align:center;gap:5px;min-width:0;
background:radial-gradient(ellipse at 50% 14%,#6a76c337,transparent 62%),var(--panel);padding:12px}
.card.earned{border:1px solid #ba9653;box-shadow:inset 0 0 24px #dca85515}
.card.pending{border-style:solid}.card.pending svg{opacity:.68}.card.locked{border-style:dashed}
.card.locked svg{filter:grayscale(.85);opacity:.8}.top{position:relative;display:grid;justify-items:center;gap:6px;width:100%}
.card svg{width:min(100%,130px);height:auto;filter:drop-shadow(0 5px 5px #0007)}
.tag{font-size:.72rem;letter-spacing:.07em;font-weight:750;border:1px solid var(--line);
border-radius:16px;padding:2px 8px;direction:ltr}.state{font-weight:750;font-size:.86rem;color:var(--muted)}
.earned .state{color:var(--accent)}.card h3{margin:0;font-size:1.05rem;line-height:1.4}
.card p{font-size:.88rem}.card progress{margin-top:auto}.summary{font-size:2.2rem;font-weight:850;color:var(--gold)}
footer{border-top:1px solid var(--line);padding-top:16px;margin-top:12px;font-size:.85rem}
@media(max-width:850px){.layout{grid-template-columns:1fr}.side{grid-row:1;display:grid;grid-template-columns:1fr 1fr;gap:12px}.side .panel{margin:0}}
@media(max-width:480px){main{padding:16px 12px}.hero{padding:18px 14px;gap:10px;min-height:130px}.gallery{grid-template-columns:repeat(2,minmax(0,1fr))}.side{grid-template-columns:1fr}.card{padding:9px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
"""


def _quest_panel(quest: QuestProgress, fa: bool) -> str:
    title = "مأموریت روزانه" if fa else "Daily quest"
    labels = {
        "review": ("Review Expedition", "مأموریت مرور"),
        "explore": ("Discovery Quest (optional)", "اکتشاف اختیاری"),
        "rest": ("Rest Camp — no penalty", "اردوگاه استراحت؛ بدون جریمه"),
        "off": ("Quest off", "مأموریت غیرفعال"),
    }
    label = labels[quest.plan.kind][int(fa)]
    details = ""
    if quest.target:
        status = (
            ("تکمیل شد" if fa else "Completed")
            if quest.reached
            else ("در حال پیشرفت" if fa else "In progress")
        )
        if quest.expired:
            status = "پایان بازه روزانه؛ بدون جریمه" if fa else "Day ended — no penalty"
        details = (
            f"<p><bdi>{quest.completed} / {quest.target}</bdi></p>"
            f'<progress value="{quest.completed}" max="{quest.target}" '
            f'aria-label="{title}"></progress><p>{status}</p>'
        )
    return (
        f'<section class="panel" id="daily-quest"><h2>{title}</h2><p>{label}</p>'
        f'<p class="muted"><bdi>{quest.plan.local_date.isoformat()}</bdi></p>{details}</section>'
    )


def _personal_panel(result: PersonalBestReport, fa: bool) -> str:
    title = "رکورد شخصی مرور" if fa else "Personal review best"
    note = (
        "مشارکت، نه سنجش تسلط؛ بازه ۲۸ روز گذشته"
        if fa
        else "Participation, not mastery; previous 28 days"
    )
    details = "هنوز روز قابل‌مقایسه‌ای ثبت نشده است." if fa else "No comparable review day yet."
    if len(result.policy.changes) != 1:
        details = (
            "مقایسه با تاریخچه تغییر منطقه زمانی فعلاً پشتیبانی نمی‌شود."
            if fa
            else "Comparison with zone-history changes is not yet supported."
        )
    if result.latest is not None:
        latest = result.latest
        current = "آخرین روز مرور" if fa else "Latest review day"
        sample = "روزهای قبلی هم‌سقف و هم‌تعداد" if fa else "Earlier matching review days"
        details = (
            f"<p>{current}: <bdi>{latest.local_date.isoformat()}</bdi></p>"
            f"<p><strong><bdi>{latest.completed} / {latest.target}</bdi></strong></p>"
            f"<p>{sample}: <bdi>{result.prior_count}</bdi></p>"
        )
        if result.prior_best is None:
            message = (
                "حداقل سه روز قبلی قابل‌مقایسه لازم است."
                if fa
                else "At least three earlier matching days are needed."
            )
        else:
            best = "بهترین نتیجه قبلی" if fa else "Prior best"
            details += f"<p>{best}: <bdi>{result.prior_best} / {latest.target}</bdi></p>"
            message = (
                ("رکورد شخصی تازه!" if fa else "New personal best!")
                if result.new_best
                else ("هر روز متفاوت است؛ استراحت مجاز است." if fa else "Rest days are welcome.")
            )
        details += f"<p>{message}</p>"
    return (
        f'<section class="panel" id="personal-best"><h2>{title}</h2>'
        f'<p class="muted">{note}</p>{details}</section>'
    )


def render_gallery(
    report: ParticipationReport,
    *,
    language: str = "en",
    quest: QuestProgress | None = None,
    personal_best: PersonalBestReport | None = None,
    assets_dir: Path | None = None,
    demo_xp: bool = False,
    show_xp: bool = False,
) -> str:
    """Produce self-contained HTML; never include learner IDs or event references."""
    if language not in _COPY:
        raise ValueError("Unsupported gallery language")
    fa = language == "fa"
    if demo_xp and report.scope.learner_id != "synthetic-demo":
        raise ValueError("XP pilot is restricted to the disposable demo")
    xp_panel = ""
    if demo_xp:
        xp_panel = render_demo_panel(report, fa=fa)
    elif show_xp:
        xp_panel = render_progression_panel(report, fa=fa)
    if quest is not None and (
        quest.plan.scope != report.scope
        or quest.plan.policy != report.day_policy
        or quest.evaluated_at != report.evaluated_at
        or quest.weekly != report.weekly
    ):
        raise ValueError("Quest report mismatch")
    quest_panel = _quest_panel(quest, fa) if quest is not None else ""
    if personal_best is not None and (
        personal_best.scope != report.scope
        or personal_best.policy != report.day_policy
        or personal_best.evaluated_at != report.evaluated_at
    ):
        raise ValueError("Personal best report mismatch")
    personal_panel = _personal_panel(personal_best, fa) if personal_best is not None else ""
    title, subtitle, goal, days, off, reached, rest, earned, pending, locked, *tail = _COPY[
        language
    ]
    earned_on, evidence, footer, scientific, as_of, collection = tail
    direction = "rtl" if fa else "ltr"
    motto = "گام‌های کوچک، پیشرفت‌های بزرگ" if fa else "Small steps. Big progress!"
    profile = "مسیر یادگیری شما" if fa else "Your learning adventure"
    brand_line = "یادگیری · تمرین · رشد" if fa else "Learn · Practice · Grow"
    art = AdventureArt(assets_dir)
    cards = []
    locked_cards = []
    for item in report.progress:
        en, persian, criterion_en, criterion_fa = _LABELS[item.rule_id]
        name, criterion = (persian, criterion_fa) if fa else (en, criterion_en)
        state = "locked" if item.locked_reason else "earned" if item.award else "pending"
        status = {"locked": locked, "earned": earned, "pending": pending}[state]
        marker = {"locked": "🔒", "earned": "✓", "pending": "○"}[state]
        details = f'<p class="muted">{scientific}</p>'
        if state != "locked" and item.target is not None:
            count, target = item.count, item.target
            details = (
                f"<p><bdi>{count} / {target}</bdi></p>"
                f'<progress value="{min(count, target)}" max="{target}" '
                f'aria-label="{escape(name)}"></progress><p class="muted">{evidence}</p>'
            )
            if item.award:
                day = report.day_policy.local_day(item.award.earned_at).isoformat()
                details += f'<p class="muted">{earned_on}: <bdi>{day}</bdi></p>'
        group = locked_cards if state == "locked" else cards
        group.append(
            f'<li class="card {state}"><div class="top">{art.badge(item.rule_id)}'
            f'<span class="tag">{escape(item.tag)}</span></div>'
            f'<span class="state"><span aria-hidden="true">{marker}</span> {status}</span>'
            f"<h3>{name}</h3><p>{criterion}</p>{details}</li>"
        )
    week = report.weekly
    goal_details = f"<p>{off}</p>"
    if week.target is not None:
        goal_details = (
            f"<p><strong><bdi>{week.active_days} / {week.target}</bdi></strong> {days}</p>"
            f'<progress value="{min(week.active_days, week.target)}" max="{week.target}" '
            f'aria-label="{goal}"></progress><p>{reached if week.reached else rest}</p>'
        )
    total = sum(item.award is not None and not item.locked_reason for item in report.progress)
    available = sum(item.locked_reason is None for item in report.progress)
    return (
        f'<!doctype html><html lang="{language}" dir="{direction}"><head>'
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">'
        f'<meta http-equiv="Content-Security-Policy" content="{CSP}">'
        f"<title>Konkeroo — {title}</title><style>{_CSS}{SHARED_CSS}{GALLERY_CSS}</style></head>"
        f"<body>{art.image(WORLD, css_class='world-art')}<main>"
        f'<header><div>{art.brand()}<p class="muted">{brand_line}</p></div>'
        f'<div class="nav">{title}</div></header>'
        f'<section class="hero">{art.image(BANNER, css_class="hero-banner")}'
        f"{art.image(TROPHY, css_class='hero-trophy')}"
        f'<div class="hero-copy"><h1>{title}</h1><p>{motto}</p></div>'
        f'<div class="mascot">{art.image(MASCOT)}</div></section>'
        f'<div class="layout"><section class="panel profile-panel"><div>'
        f"{art.image(PROFILE, css_class='profile-art')}</div><div><h2>{profile}</h2>"
        f'<div class="summary"><bdi>{total} / {available}</bdi></div>'
        f'<p>{collection}</p><p class="muted">{subtitle}</p></div></section>'
        f'<div><section class="panel"><h2>{collection}</h2>'
        f'<ul class="gallery">{"".join(cards)}</ul></section>'
        f'<section class="panel"><h2>{scientific}</h2>'
        f'<ul class="gallery">{"".join(locked_cards)}</ul></section></div>'
        f'<aside class="side"><section class="goal">'
        f"<h2>{art.image(CALENDAR, css_class='calendar-art')}{goal}</h2>"
        f'<p class="muted"><bdi>{week.week_start.isoformat()}</bdi> — '
        f"{as_of}: <bdi>{week.as_of.isoformat()}</bdi></p>{goal_details}</section>"
        f"{xp_panel}{quest_panel}{personal_panel}</aside></div>"
        f'<footer class="muted">{footer} · {escape(report.rule_version)} · '
        f"{ART_VERSION}</footer></main></body></html>"
    )


def _zone(value: str) -> ZoneChange:
    try:
        effective, name = value.split("=", 1)
        return ZoneChange(int(effective), name)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("Expected UTC_EPOCH=IANA_ZONE") from exc


def main(argv: list[str] | None = None, *, demo_xp: bool = False) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    for flag in ("content", "catalog", "learner-db", "output"):
        parser.add_argument(f"--{flag}", type=Path, required=True)
    for flag in ("content-sha256", "catalog-sha256", "review-sha256", "audit-sha256", "learner-id"):
        parser.add_argument(f"--{flag}", required=True)
    parser.add_argument("--zone", type=_zone, action="append", required=True)
    parser.add_argument("--language", choices=("en", "fa"), default="en")
    parser.add_argument("--weekly-target", type=int, choices=range(1, 8), default=5)
    parser.add_argument("--no-weekly-goal", action="store_true")
    parser.add_argument("--quest-dir", type=Path)
    parser.add_argument("--personal-best", action="store_true")
    parser.add_argument("--assets-dir", type=Path)
    xp = parser.add_mutually_exclusive_group()
    xp.add_argument("--xp", dest="show_xp", action="store_true", help="Opt in to participation XP")
    xp.add_argument("--no-xp", dest="show_xp", action="store_false", help="Omit XP")
    parser.set_defaults(show_xp=False)
    args = parser.parse_args(argv)
    if demo_xp and args.show_xp:
        parser.error("Use a single XP display option")
    if args.personal_best and args.quest_dir is None:
        parser.error("--personal-best requires --quest-dir")
    try:
        policy = DayPolicy(tuple(args.zone))
        # Never initialize or migrate the original learner file. Read a private temporary backup.
        with TemporaryDirectory() as directory:
            copy = Path(directory) / "learner.sqlite3"
            source = args.learner_db.resolve(strict=True)
            for suffix in ("-wal", "-shm", "-journal"):
                if Path(str(source) + suffix).exists():
                    raise ValueError("Close other clients and checkpoint the learner database")
            uri = source.as_uri() + "?mode=ro"
            with closing(sqlite3.connect(uri, uri=True)) as original:
                if original.execute("PRAGMA user_version").fetchone()[0] not in (2, 3):
                    raise ValueError("Expected an existing V2 or V3 learner database")
                with closing(sqlite3.connect(copy)) as destination:
                    original.backup(destination)
            store = EvidenceEventStore(
                args.content,
                args.content_sha256,
                copy,
                args.catalog,
                args.catalog_sha256,
                allow_migration=True,
            )
            try:
                now = int(time.time())
                report = evaluate_participation(
                    store,
                    args.learner_id,
                    policy,
                    now,
                    review_sha256=args.review_sha256,
                    audit_sha256=args.audit_sha256,
                    weekly_target=None if args.no_weekly_goal else args.weekly_target,
                )
                quest = None
                if args.quest_dir is not None:
                    plan = retained_daily_plan(store, report.scope, policy, now, args.quest_dir)
                    if plan is not None:
                        quest = evaluate_from_store(
                            store, plan, now, weekly_target=report.weekly.target
                        )
                personal = None
                if args.personal_best and args.quest_dir is not None:
                    personal = evaluate_personal_best(
                        store, report.scope, policy, now, args.quest_dir
                    )
                html = render_gallery(
                    report,
                    language=args.language,
                    quest=quest,
                    personal_best=personal,
                    assets_dir=args.assets_dir,
                    demo_xp=demo_xp,
                    show_xp=args.show_xp,
                )
            finally:
                store.close()
        # Exclusive creation protects all existing files, including content and learner inputs.
        descriptor = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(descriptor, "w", encoding="utf-8") as output:
            output.write(html)
    except (ValueError, TypeError, OSError, sqlite3.Error) as exc:
        sys.stderr.write(
            f"Konkeroo gallery error ({type(exc).__name__}); check private inputs and Adventure assets.\n"
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
