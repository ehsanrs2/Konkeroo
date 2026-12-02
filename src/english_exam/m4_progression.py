"""Finite cosmetic participation projection; not a grant ledger or mastery score."""

from dataclasses import dataclass

from english_exam.m4_achievements import DAY_POLICY_VERSION, RULE_VERSION, TIER, ParticipationReport

PROGRESSION_VERSION = "participation-xp-v1"
MILESTONES = ("first_step", "steady_learner", "review_ranger", "comeback", "word_explorer")
XP_PER_MILESTONE = 100
MAX_XP = len(MILESTONES) * XP_PER_MILESTONE
LEVEL_TITLES = (
    ("Trailhead", "آغاز مسیر"),
    ("Scout", "پیشاهنگ"),
    ("Pathfinder", "راه‌یاب"),
    ("Voyager", "رهسپار"),
    ("Adventurer", "ماجراجو"),
    ("Expedition complete", "پایان سفر نخست"),
)
_LOCKED = frozenset(("memory_keeper", "context_detective", "exam_ready"))
_TARGETS = dict(zip(MILESTONES, (1, 5, 25, 1, 25), strict=True))


@dataclass(frozen=True)
class Progression:
    earned: tuple[str, ...]
    xp: int
    level: int


def from_milestones(ids: tuple[str, ...]) -> Progression:
    """Calculate the finite display value from unique, allowed participation identities."""
    if any(item not in MILESTONES for item in ids):
        raise ValueError("Unknown preview milestone")
    earned = tuple(item for item in MILESTONES if item in ids)
    return Progression(earned, len(earned) * XP_PER_MILESTONE, len(earned) + 1)


def project_progression(report: ParticipationReport) -> Progression:
    """Project an already evaluated report, within its exact scope and rule versions."""
    if report.rule_version != RULE_VERSION or report.day_policy_version != DAY_POLICY_VERSION:
        raise ValueError("Unsupported participation rules")
    by_id = {item.rule_id: item for item in report.progress}
    if len(by_id) != len(report.progress) or set(by_id) != set(MILESTONES) | _LOCKED:
        raise ValueError("Invalid participation rule set")
    earned = []
    for rule, item in by_id.items():
        if rule in _LOCKED:
            if not item.locked_reason or item.award is not None or item.target is not None:
                raise ValueError("Scientific rule must remain locked")
            continue
        if (
            item.locked_reason is not None
            or item.target != _TARGETS[rule]
            or type(item.count) is not int
            or item.count < 0
            or (item.count >= item.target) != (item.award is not None)
        ):
            raise ValueError("Invalid participation progress")
        award = item.award
        if award is not None:
            if (
                award.identity != (report.scope, rule, RULE_VERSION, TIER)
                or not 0 <= award.earned_at <= report.evaluated_at
                or not award.evidence_event_ids
            ):
                raise ValueError("Participation award mismatch")
            earned.append(rule)
    return from_milestones(tuple(earned))


def render_progression_panel(
    report: ParticipationReport, *, fa: bool, demo: bool = False
) -> str:
    """Optional native disclosure from a validated participation report."""
    panel_id = "demo-progression" if demo else "participation-progression"
    result = project_progression(report)
    heading = "پیشرفت ماجراجویی (اختیاری)" if fa else "Adventure progression (optional)"
    title = LEVEL_TITLES[result.level - 1][int(fa)]
    level = "سطح" if fa else "Level"
    label = "دستاوردهای مشارکتی" if fa else "Participation milestones"
    notice = (
        "آزمایشی؛ فقط مشارکت، نه مهارت زبان. پنهان کردن این پنل دستاوردها را تغییر نمی‌دهد."
        if fa
        else "Experimental; participation only, not proficiency. Hiding this panel changes no badges."
    )
    help_text = (
        "برای پنهان یا نمایش دوباره، عنوان را انتخاب کنید."
        if fa
        else "Select the heading to hide or show this panel."
    )
    return (
        f'<section class="panel" id="{panel_id}">'
        f"<details open><summary>{heading}</summary>"
        f'<p class="muted">{help_text}</p>'
        f"<p><strong>{level} <bdi>{result.level} / 6</bdi></strong> — {title}</p>"
        f"<p><bdi>{result.xp} / {MAX_XP} XP</bdi></p>"
        f'<progress value="{len(result.earned)}" max="5" aria-label="{label}"></progress>'
        f"<p>{notice}</p></details></section>"
    )


def render_demo_panel(report: ParticipationReport, *, fa: bool) -> str:
    """Retain the existing disposable demo panel contract."""
    return render_progression_panel(report, fa=fa, demo=True)
