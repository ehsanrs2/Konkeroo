"""Offline synthetic context-first vocabulary and morphology demonstration."""

import argparse
import base64
import hashlib
import html
import os
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from english_exam.m4_adventure_art import CSP, DEFAULT_ROOT, MASCOT, AdventureArt

VERSION = "context-morphology-demo-v1"
TOKEN = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)*")


@dataclass(frozen=True)
class Lesson:
    target: str
    pos: str
    study: str
    practice: str
    meaning: str
    translation: str
    practice_translation: str
    morphology: str
    parts: tuple[tuple[str, str, str, str], ...]
    note: str
    transfer: tuple[str, str, str] | None = None


# Original demonstration material, not exam excerpts or official answers.
LESSONS = (
    Lesson(
        "unpredictable",
        "Adjective",
        "The system's behavior became unpredictable under heavy load.",
        "Mountain weather can be unpredictable in spring.",
        "غیرقابل پیش‌بینی",
        "رفتار سیستم تحت بار سنگین غیرقابل پیش‌بینی شد.",
        "آب‌وهوای کوهستان در بهار می‌تواند غیرقابل پیش‌بینی باشد.",
        "transparent",
        (
            ("un-", "Prefix", "نفی", "un"),
            ("predict", "Base", "پیش‌بینی کردن", "predict"),
            ("-able", "Suffix", "قابل انجام", "able"),
        ),
        "predict → predictable (adjective) → unpredictable (negative adjective). "
        "The suffix -able expresses possibility here; un- negates it.",
        (
            "unavoidable",
            "The repair caused an unavoidable delay.",
            "اجتناب‌ناپذیر؛ un- + avoid + -able. A delay that cannot be avoided.",
        ),
    ),
    Lesson(
        "reusable",
        "Adjective",
        "The team developed a reusable software component.",
        "She bought a reusable water bottle for her trip.",
        "قابل استفاده مجدد",
        "تیم یک مؤلفه نرم‌افزاری قابل استفاده مجدد توسعه داد.",
        "او برای سفرش یک بطری آب قابل استفاده مجدد خرید.",
        "transparent",
        (
            ("re-", "Prefix", "دوباره", "re"),
            ("use", "Base", "استفاده کردن", "us"),
            ("-able", "Suffix", "قابل انجام", "able"),
        ),
        "reuse → reusable: the final e is dropped before -able here. "
        "Do not treat this spelling change as a universal rule.",
        (
            "refillable",
            "The shop sells refillable ink cartridges.",
            "قابل پر کردن مجدد؛ re- + fill + -able.",
        ),
    ),
    Lesson(
        "misinterpret",
        "Verb",
        "A poorly labeled chart can cause readers to misinterpret the results.",
        "Without enough context, you may misinterpret her message.",
        "به‌اشتباه تفسیر کردن",
        "نموداری با برچسب‌گذاری نامناسب ممکن است باعث شود خوانندگان نتایج را اشتباه تفسیر کنند.",
        "بدون بافت کافی، ممکن است پیام او را اشتباه تفسیر کنید.",
        "transparent",
        (
            ("mis-", "Prefix", "به‌اشتباه", "mis"),
            ("interpret", "Base", "تفسیر کردن", "interpret"),
        ),
        "mis- changes the meaning of interpret; both remain verbs. "
        "Not every word beginning with mis has this prefix.",
        (
            "miscalculate",
            "The engineer may miscalculate the required capacity.",
            "اشتباه محاسبه کردن؛ mis- + calculate.",
        ),
    ),
    Lesson(
        "robust",
        "Adjective",
        "A robust backup system continues to work when a server fails.",
        "The experiment needs a robust method that can handle noisy data.",
        "مقاوم؛ قابل اتکا در شرایط دشوار",
        "یک سیستم پشتیبان مقاوم هنگام خرابی سرور همچنان کار می‌کند.",
        "آزمایش به روشی مقاوم نیاز دارد که بتواند داده‌های نویزی را مدیریت کند.",
        "no_affix",
        (),
        "No productive prefix or suffix is taught for this word. Learn its meaning in context.",
    ),
    Lesson(
        "understand",
        "Verb",
        "The diagram helps students understand the algorithm.",
        "I need more information to understand the problem.",
        "فهمیدن؛ درک کردن",
        "نمودار به دانشجویان کمک می‌کند الگوریتم را درک کنند.",
        "برای درک مسئله به اطلاعات بیشتری نیاز دارم.",
        "opaque",
        (),
        "Do not infer the modern meaning from under + stand. Learn the whole word in context.",
    ),
)


def _span(sentence: str, word: str) -> re.Match:
    if not isinstance(sentence, str) or not isinstance(word, str):
        raise TypeError("Expected sentence and target strings")
    matches = [match for match in TOKEN.finditer(sentence) if match.group().lower() == word]
    if len(matches) != 1 or len(TOKEN.findall(sentence)) < 4:
        raise ValueError("Expected one target in an example sentence")
    if not sentence.endswith((".", "?", "!")):
        raise ValueError("Expected sentence punctuation")
    return matches[0]


def validate(lessons: tuple[Lesson, ...]) -> None:
    if not lessons:
        raise ValueError("Empty demo")
    targets = {lesson.target for lesson in lessons}
    if len(targets) != len(lessons):
        raise ValueError("Duplicate target")
    transfer_targets = set()
    for lesson in lessons:
        if TOKEN.fullmatch(lesson.target) is None or lesson.target != lesson.target.lower():
            raise ValueError("Invalid target")
        _span(lesson.study, lesson.target)
        _span(lesson.practice, lesson.target)
        if " ".join(lesson.study.lower().split()) == " ".join(lesson.practice.lower().split()):
            raise ValueError("Practice context must differ")
        required = (
            lesson.pos,
            lesson.meaning,
            lesson.translation,
            lesson.practice_translation,
            lesson.note,
        )
        if not all(value.strip() for value in required):
            raise ValueError("Missing teaching material")
        if lesson.morphology == "transparent":
            roles = [role for _, role, _, _ in lesson.parts]
            if roles.count("Base") != 1 or not 2 <= len(roles) <= 3:
                raise ValueError("Expected explicit affix and base")
            base = roles.index("Base")
            if any(role != "Prefix" for role in roles[:base]) or any(
                role != "Suffix" for role in roles[base + 1 :]
            ):
                raise ValueError("Invalid component order")
            if any(
                not part.strip() or not gloss.strip() or not surface.isalpha()
                for part, _, gloss, surface in lesson.parts
            ):
                raise ValueError("Missing component explanation")
            if "".join(surface for _, _, _, surface in lesson.parts) != lesson.target:
                raise ValueError("Component spellings must reconstruct target")
            if lesson.transfer is None:
                raise ValueError("Missing inference task")
        elif lesson.morphology in ("no_affix", "opaque"):
            if lesson.parts or lesson.transfer is not None:
                raise ValueError("Do not force segmentation")
        else:
            raise ValueError("Unknown morphology status")
        if lesson.transfer is not None:
            target, sentence, feedback = lesson.transfer
            if target in targets or target in transfer_targets or not feedback.strip():
                raise ValueError("Transfer example must be a distinct unstudied form")
            _span(sentence, target)
            transfer_targets.add(target)


def _highlight(sentence: str, target: str) -> str:
    match = _span(sentence, target)
    return (
        html.escape(sentence[: match.start()])
        + "<mark>"
        + html.escape(match.group())
        + "</mark>"
        + html.escape(sentence[match.end() :])
    )


CSS = """
:root{color-scheme:dark;font:16px/1.6 system-ui,sans-serif;color:#f2edf9;background:#101426}
*{box-sizing:border-box}body{margin:0;padding:24px 16px 48px}main{max-width:800px;margin:auto}
header{display:flex;align-items:center;gap:12px;margin-bottom:24px}
.brand-art{display:flex;align-items:center;gap:12px;min-width:0}
.brand-mark{width:48px;height:auto}.brand-wordmark{width:142px;max-width:45vw;height:auto}
header span{margin-left:auto;color:#c3c4da;font-size:.8rem}
.hero{display:flex;align-items:center;justify-content:space-between;gap:16px;padding:12px 0 20px}
.hero img{width:105px;height:auto}.hero h1{font-size:clamp(1.5rem,5vw,2.25rem);line-height:1.18;margin:4px 0}
p{margin:.6em 0}.sub{color:#c4c3da;font-size:.9rem}.tag{letter-spacing:.08em;text-transform:uppercase;color:#e2bf81;font-size:.75rem;font-weight:700}
.panel{background:#1c2139;border:1px solid #494465;border-radius:18px;padding:clamp(16px,4vw,28px);box-shadow:0 12px 32px #080a16aa}
.controls{display:flex;gap:10px;flex-wrap:wrap;align-items:center;margin-top:18px}button,select,textarea{font:inherit}
button{color:#f7f1ff;background:#514576;border:1px solid #a899d1;border-radius:10px;padding:10px 16px;cursor:pointer;font-weight:600}
button.primary{background:#e5bf78;color:#201725;border-color:#e5bf78}
button:focus-visible,select:focus-visible,textarea:focus-visible,[tabindex]:focus-visible{outline:3px solid #e5bf78;outline-offset:4px}
select{background:#242b45;color:#fff;border:1px solid #8179a4;border-radius:8px;padding:8px;max-width:100%}
h2{font-size:1.5rem;line-height:1.3;margin:0 0 8px}h3{font-size:1rem;color:#e2bf81;margin:20px 0 8px}
.example{background:#11192c;border-left:3px solid #d0a56a;border-radius:8px;padding:18px;font-size:1.18rem;margin:12px 0}
mark{background:#e8c380;color:#211727;border-radius:4px;padding:0 3px;font-weight:650;overflow-wrap:anywhere}
.feedback{border-top:1px solid #55516b;margin-top:20px;padding-top:12px}.fa{direction:rtl;text-align:right;font-size:1.1rem}
.parts{display:grid;grid-template-columns:repeat(auto-fit,minmax(110px,1fr));gap:8px;margin:12px 0}
.part{border:1px solid #7766a3;background:#30294c;border-radius:10px;padding:12px}.part b{display:block;font-size:1.15rem;color:#e9c98e}
textarea{display:block;width:100%;background:#101627;color:#fff;border:1px solid #8179a4;border-radius:9px;min-height:82px;padding:12px;resize:vertical}
[hidden]{display:none!important}footer{font-size:.8rem;color:#bfc2d8;padding:16px 0}
@media(max-width:420px){body{padding:16px 10px}.hero img{width:73px}header span{display:none}.controls button{flex:1 1 135px}}
"""

JS = """
(() => {
 const lessons = [...document.querySelectorAll('.lesson')];
 const chooser = document.getElementById('choose');
 const status = document.getElementById('status');
 let current = 0;
 function openStage(lesson, stage) {
   lesson.querySelectorAll('.stage').forEach(p => { p.hidden = p.dataset.stage !== stage; });
   lesson.querySelectorAll('textarea').forEach(p => p.value = '');
   const panel = lesson.querySelector('[data-stage="' + stage + '"]');
   panel.querySelectorAll('.feedback').forEach(p => p.hidden = true);
   panel.querySelectorAll('[data-reveal]').forEach(b => b.hidden = false);
   panel.querySelectorAll('[data-requires-reveal]').forEach(b => b.hidden = true);
   status.textContent = 'Lesson ' + (current + 1) + ' of ' + lessons.length + ' · ' + stage;
   panel.querySelector('h2').focus();
 }
 function openLesson(index) {
   current = index; chooser.value = String(index);
   lessons.forEach((l,i) => {
     l.hidden = i !== current;
     l.querySelectorAll('textarea').forEach(p => p.value = '');
   });
   openStage(lessons[current], 'study');
 }
 chooser.addEventListener('change', () => openLesson(Number(chooser.value)));
 document.addEventListener('click', e => {
   const button = e.target.closest('button'); if (!button) return;
   const lesson = lessons[current]; const stage = button.closest('.stage');
   if (!stage || stage.hidden || !lesson.contains(stage) || button.hidden) return;
   if (button.hasAttribute('data-reveal')) {
     const feedback = stage.querySelector('.feedback');
     feedback.hidden = false;
     stage.querySelectorAll('[data-reveal]').forEach(b => b.hidden = true);
     stage.querySelectorAll('[data-requires-reveal]').forEach(b => b.hidden = false);
     feedback.querySelector('[tabindex]').focus();
   } else if (button.dataset.go) { openStage(lesson, button.dataset.go); }
   else if (button.hasAttribute('data-next')) { openLesson((current + 1) % lessons.length); }
 });
 openLesson(0);
})();
"""


def _lesson_html(lesson: Lesson, index: int) -> str:
    e = html.escape
    parts = "".join(
        f'<div class="part"><small>{e(role)}</small><b>{e(part)}</b>'
        f'<span class="fa" lang="fa">{e(gloss)}</span></div>'
        for part, role, gloss, _ in lesson.parts
    )
    morphology = f'<div class="parts">{parts}</div>' if parts else ""
    transfer_button = (
        '<button class="primary" data-go="word-parts" data-requires-reveal hidden>'
        "Recall word parts</button>"
        if lesson.transfer
        else '<button class="primary" data-next data-requires-reveal hidden>Next lesson</button>'
    )
    transfer = ""
    parts_practice = ""
    if lesson.transfer:
        affixes = " and ".join(part for part, role, _, _ in lesson.parts if role != "Base")
        parts_practice = f"""<section class="stage" data-stage="word-parts" hidden>
        <h2 tabindex="-1">Recall word parts</h2>
        <p class="example">{_highlight(lesson.practice, lesson.target)}</p>
        <label for="parts-{index}">What does {e(affixes)} contribute to the meaning here?</label>
        <textarea id="parts-{index}" autocomplete="off" spellcheck="false"></textarea>
        <div class="controls"><button class="primary" data-reveal>Reveal after attempting</button>
        <button data-reveal>Skip and reveal</button></div>
        <div class="feedback" hidden><h3 tabindex="-1">Compare with the word structure</h3>
        {morphology}<p>{e(lesson.note)}</p><p class="sub">No automatic grading.</p></div>
        <div class="controls"><button data-go="study">Restudy</button>
        <button class="primary" data-go="transfer" data-requires-reveal hidden>
        Try a new word</button></div></section>"""
        word, sentence, feedback = lesson.transfer
        transfer = f"""<section class="stage" data-stage="transfer" hidden>
        <h2 tabindex="-1">Infer a new word</h2>
        <p class="sub">Use the word parts and the sentence.
        This is a contextual inference task, not an unaided recall score.</p>
        <p class="example">{_highlight(sentence, word)}</p>
        <label for="transfer-{index}">Your interpretation (optional)</label>
        <textarea id="transfer-{index}" autocomplete="off" spellcheck="false"></textarea>
        <div class="controls"><button class="primary" data-reveal>Reveal explanation</button>
        <button data-reveal>Skip and reveal</button></div>
        <div class="feedback" hidden><h3 tabindex="-1">Compare with the explanation</h3>
        <p lang="fa" dir="auto">{e(feedback)}</p>
        <p class="sub">No automatic grading or mastery transfer.</p></div>
        <div class="controls"><button data-go="study">Restudy</button>
        <button class="primary" data-next data-requires-reveal hidden>Next lesson</button>
        </div></section>"""
    return f"""<article class="lesson panel" hidden>
    <section class="stage" data-stage="study" hidden>
      <p class="tag">Study · {e(lesson.pos)}</p><h2 tabindex="-1">{e(lesson.target)}</h2>
      <p class="example">{_highlight(lesson.study, lesson.target)}</p>
      <p class="sub">Read the sentence and consider the highlighted word in context.</p>
      <button class="primary" data-reveal>Reveal meaning and word parts</button>
      <div class="feedback" hidden><h3 tabindex="-1">Meaning in this sentence</h3>
      <p class="fa" lang="fa"><b>{e(lesson.meaning)}</b></p>
      <p class="fa" lang="fa">{e(lesson.translation)}</p>
      <h3>Word parts</h3>{morphology}<p>{e(lesson.note)}</p></div>
      <div class="controls"><button class="primary" data-go="practice" data-requires-reveal hidden>
      Practice in another sentence</button></div>
    </section>
    <section class="stage" data-stage="practice" hidden><h2 tabindex="-1">Recall in context</h2>
      <p class="example">{_highlight(lesson.practice, lesson.target)}</p>
      <label for="recall-{index}">Recall the meaning (type it or think it)</label>
      <textarea id="recall-{index}" autocomplete="off" spellcheck="false"></textarea>
      <div class="controls"><button class="primary" data-reveal>Reveal after attempting</button>
      <button data-reveal>Skip and reveal</button></div>
      <div class="feedback" hidden><h3 tabindex="-1">Compare with the meaning</h3>
      <p class="fa" lang="fa"><b>{e(lesson.meaning)}</b></p>
      <p class="fa" lang="fa">{e(lesson.practice_translation)}</p>
      <p class="sub">Your response is not graded or saved.</p></div>
      <div class="controls"><button data-go="study">Restudy</button>{transfer_button}</div>
    </section>{parts_practice}{transfer}</article>"""


def render(assets_dir: Path = DEFAULT_ROOT, lessons: tuple[Lesson, ...] = LESSONS) -> str:
    validate(lessons)
    art = AdventureArt(assets_dir)
    script_hash = base64.b64encode(hashlib.sha256(JS.encode()).digest()).decode("ascii")
    csp = f"{CSP}; script-src 'sha256-{script_hash}'; connect-src 'none'"
    options = "".join(f'<option value="{i}">Lesson {i + 1}</option>' for i in range(len(lessons)))
    cards = "".join(_lesson_html(lesson, i) for i, lesson in enumerate(lessons))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="{csp}">
    <title>Konkeroo — Context &amp; Morphology Pilot</title><style>{CSS}</style></head>
    <body><main><header>{art.brand()}<span>Learning lab / {VERSION}</span></header>
    <div class="hero"><div><p class="tag">Synthetic learning lab</p>
    <h1>Learn words in context</h1><p class="sub">Meaning, word parts, and a new sentence.</p>
    </div>{art.image(MASCOT)}</div>
    <p class="sub">Original demo examples — not exam excerpts.
    No XP, saved answers, grading or scheduler changes.</p>
    <p><label for="choose">Choose a lesson </label><select id="choose">{options}</select></p>
    <p id="status" role="status" class="sub"></p>
    <noscript>This interactive demo requires local JavaScript. No network access is needed.</noscript>
    {cards}<footer>Responses remain only in this page while open. Do not enter personal information.
    Word structure is reviewed provisionally; this is not a secure test or a validated learning
    intervention.</footer></main><script>{JS}</script></body></html>"""


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--assets-dir", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        data = render(args.assets_dir).encode("utf-8")
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Context demo failed ({type(exc).__name__}); check inputs.\n")
        return 1
    print(f"Created synthetic context demo: {len(LESSONS)} lessons; no learner data.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
