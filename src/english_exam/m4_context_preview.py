"""Read-only offline preview of pinned provisional contextual lessons."""

import argparse
import base64
import hashlib
import html
import os
import sys
from pathlib import Path

from english_exam.m4_adventure_art import CSP, DEFAULT_ROOT, MASCOT, AdventureArt
from english_exam.m4_context_bank import _load
from english_exam.m4_context_catalog import validate_pairs
from english_exam.m4_context_demo import CSS, JS, _highlight
from english_exam.m4_context_transfer import validate_probes

VERSION = "context-bank-preview-v3"


def _card(row, note, repeated, index, probe=None):
    e = html.escape
    source = e(row["source_question_id"]) + " · " + e(row["source_span"]["kind"])
    warning = (
        '<p class="sub">Repeated sentence pair in another unit; not independent transfer.</p>'
        if repeated
        else ""
    )
    morphology = row["morphology"]
    parts = "<p>Morphology unresolved — no forced segmentation.</p>"
    if morphology:
        affix = morphology["affix"]
        affix = affix + "-" if morphology["position"] == "prefix" else "-" + affix
        parts = (
            f'<div class="parts"><div class="part"><small>Base</small>'
            f'<b>{e(morphology["base"])}</b></div><div class="part">'
            f"<small>{e(morphology['position'].title())}</small><b>{e(affix)}</b>"
            f'<span lang="fa" dir="rtl">{e(morphology["meaning_fa"])}</span></div></div>'
            f"<p>{e(morphology['meaning_en'])}</p>"
            f'<p class="sub">{e(morphology["review_note"])}</p>'
        )

    def feedback(stage):
        field = f"{stage}_fa"
        proposal = note["proposed_text_changes"].get(field)
        change = (
            f"<h3>Proposed translation — pending review</h3>"
            f'<p class="fa" lang="fa">{e(proposal)}</p>'
            if proposal
            else ""
        )
        return f"""<div class="feedback" hidden>
        <h3 tabindex="-1">Meaning in context</h3>
        <p class="fa" lang="fa"><b>{e(row["meaning_fa"])}</b></p>
        <h3>Original translation</h3><p class="fa" lang="fa">{e(row[field])}</p>
        {change}<h3>Word parts</h3>{parts}<h3>Review note — pending owner review</h3>
        <p class="fa" lang="fa">{e(note["note_fa"])}</p>
        <p class="sub">No automatic grading or mastery claim.</p></div>"""

    next_button = (
        '<button class="primary" data-next data-requires-reveal hidden>Next lesson</button>'
    )
    practice_next = next_button
    parts_next = next_button
    transfer = ""
    if probe is not None:
        parts_next = (
            '<button class="primary" data-go="transfer" data-requires-reveal hidden>'
            "Infer a new word</button>"
        )
        transfer = f"""<section class="stage" data-stage="transfer" hidden>
        <h2 tabindex="-1">Infer a new word in context</h2>
        <p class="sub">Use the sentence and the taught affix. This is provisional practice,
        not a test of whether you have ever seen this word before.</p>
        <p class="example">{_highlight(probe["sentence"], probe["target"])}</p>
        <label for="transfer-{index}">What might the highlighted word mean?</label>
        <textarea id="transfer-{index}" autocomplete="off" spellcheck="false"></textarea>
        <div class="controls"><button class="primary" data-reveal>Reveal after attempting</button>
        <button data-reveal>Skip and reveal</button></div>
        <div class="feedback" hidden><h3 tabindex="-1">Proposed interpretation</h3>
        <p class="fa" lang="fa">{e(probe["meaning_fa"])}</p>
        <p class="fa" lang="fa">{e(probe["translation_fa"])}</p>
        <p class="fa" lang="fa">{e(probe["explanation_fa"])}</p>
        <p class="sub">Base: {e(probe["base"])}; affix: {e(probe["affix"])}.</p>
        <p class="sub">Pending review. No grading or mastery transfer.</p></div>
        <div class="controls"><button data-go="study">Restudy</button>{next_button}</div>
        </section>"""
    parts_practice = ""
    if morphology:
        practice_next = (
            '<button class="primary" data-go="word-parts" data-requires-reveal hidden>'
            "Recall word parts</button>"
        )
        parts_practice = f"""<section class="stage" data-stage="word-parts" hidden>
        <h2 tabindex="-1">Recall word parts in context</h2>{warning}
        <p class="example">{_highlight(row["practice"], row["target"])}</p>
        <p class="sub">Recall the taught immediate word-formation step, not every possible root.
        This is a separate practice task, not independent transfer.</p>
        <label for="parts-{index}">What is the base, and what does the taught affix
        contribute to the meaning here?</label>
        <textarea id="parts-{index}" autocomplete="off" spellcheck="false"></textarea>
        <div class="controls"><button class="primary" data-reveal>Reveal after attempting</button>
        <button data-reveal>Skip and reveal</button></div>
        <div class="feedback" hidden><h3 tabindex="-1">Compare with the proposed word parts</h3>
        {parts}<p class="sub">Pending review. No automatic grading or mastery claim.</p></div>
        <div class="controls"><button data-go="study">Restudy</button>{parts_next}</div>
        </section>"""

    return f"""<article class="lesson panel" hidden>
    <section class="stage" data-stage="study" hidden>
    <p class="tag">Study · {e(row["pos"])}</p><h2 tabindex="-1">{e(row["target"])}</h2>
    <p class="sub">Source occurrence: {source}. Authored teaching sentence.</p>{warning}
    <p class="example">{_highlight(row["study"], row["target"])}</p>
    <button class="primary" data-reveal>Reveal meaning &amp; word parts</button>
    {feedback("study")}
    <div class="controls"><button class="primary" data-go="practice" data-requires-reveal hidden>
    Practice in another sentence</button></div></section>
    <section class="stage" data-stage="practice" hidden>
    <h2 tabindex="-1">Recall in context</h2>{warning}
    <p class="example">{_highlight(row["practice"], row["target"])}</p>
    <label for="recall-{index}">Recall the meaning (type it or think it)</label>
    <textarea id="recall-{index}" autocomplete="off" spellcheck="false"></textarea>
    <div class="controls"><button class="primary" data-reveal>Reveal after attempting</button>
    <button data-reveal>Skip and reveal</button></div>{feedback("practice")}
    <div class="controls"><button data-go="study">Restudy</button>
    {practice_next}</div></section>{parts_practice}{transfer}</article>"""


def render(bank, review, pin, assets_dir=DEFAULT_ROOT, *, transfer=None):
    pairs = list(validate_pairs(bank, review, pin))
    probes = {} if transfer is None else validate_probes(bank, transfer, pin)
    art = AdventureArt(assets_dir)
    digest = base64.b64encode(hashlib.sha256(JS.encode()).digest()).decode("ascii")
    csp = f"{CSP}; script-src 'sha256-{digest}'; connect-src 'none'"
    cards = "".join(
        _card(row, note, repeated, index, probes.get((row["artifact_sha256"], row["unit_id"])))
        for index, (row, note, repeated) in enumerate(pairs)
    )
    options = "".join(f'<option value="{i}">Lesson {i + 1}</option>' for i in range(len(pairs)))
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <meta http-equiv="Content-Security-Policy" content="{csp}">
    <title>Konkeroo — Private Context Review</title><style>{CSS}</style></head>
    <body><main><header>{art.brand()}<span>{VERSION}</span></header>
    <div class="hero"><div><p class="tag">Private review · provisional</p>
    <h1>Vocabulary in context</h1><p class="sub">Study, contextual recall, and separate word-part practice.</p>
    </div>{art.image(MASCOT)}</div>
    <p class="sub">Review proposals are not approved replacements. Original sentences are
    authored, not exam excerpts. No answers saved, no grading, XP or schedule changes.</p>
    <p><label for="choose">Choose a lesson </label><select id="choose">{options}</select></p>
    <p id="status" role="status" class="sub"></p>
    <noscript>Enable local JavaScript to use this preview.</noscript>{cards}
    <footer>Private material. Responses are temporary; do not enter personal information.
    This is not a secure test or a validated learning intervention.</footer>
    </main><script>{JS}</script></body></html>"""


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("bank", "review"):
        parser.add_argument(f"--{name}", type=Path, required=True)
        parser.add_argument(f"--{name}-sha256", required=True)
    parser.add_argument("--transfer", type=Path)
    parser.add_argument("--transfer-sha256")
    parser.add_argument("--assets-dir", type=Path, default=DEFAULT_ROOT)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        bank = _load(args.bank, args.bank_sha256)
        review = _load(args.review, args.review_sha256)
        if (args.transfer is None) != (args.transfer_sha256 is None):
            raise ValueError("Both transfer path and digest are required")
        transfer = None
        if args.transfer is not None:
            transfer = _load(args.transfer, args.transfer_sha256)
            if not isinstance(transfer, dict):
                raise ValueError("Expected transfer sidecar object")
        page = render(bank, review, args.bank_sha256, args.assets_dir, transfer=transfer)
        data = page.encode("utf-8")
        fd = os.open(args.output, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
        with os.fdopen(fd, "wb") as stream:
            stream.write(data)
    except (OSError, ValueError, TypeError, KeyError) as exc:
        sys.stderr.write(f"Context preview failed ({type(exc).__name__}); check private inputs.\n")
        return 1
    print(f"Private context review: {bank['lesson_count']} lessons; no learner writes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
