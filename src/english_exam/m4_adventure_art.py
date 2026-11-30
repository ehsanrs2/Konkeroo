"""Verified owner-supplied Adventure artwork for offline HTML exports."""

import base64
import hashlib
import json
from html import escape
from pathlib import Path

ART_VERSION = "adventure-png-v1"
MANIFEST_SHA256 = "779a45adea8486a64d454bb755c5947279d3bc2a1b30bef31b4bc083b17abc46"
DEFAULT_ROOT = Path(__file__).resolve().parents[2] / "assets" / "adventure" / "v1"
BADGES = {
    "first_step": "achievements/unlocked/badge-first-step.png",
    "steady_learner": "achievements/unlocked/badge-steady-learner.png",
    "review_ranger": "achievements/unlocked/badge-review-ranger.png",
    "comeback": "achievements/unlocked/badge-comeback.png",
    "word_explorer": "achievements/unlocked/badge-word-explorer.png",
    "memory_keeper": "achievements/locked/badge-memory-keeper-locked.png",
    "context_detective": "achievements/locked/badge-context-detective-locked.png",
    "exam_ready": "achievements/locked/badge-exam-ready-locked.png",
}
BRAND = "branding/logo-kangaroo.png"
WORDMARK = "branding/logo-wordmark.png"
PROFILE = "mascots/mascot-profile.png"
MASCOT = "mascots/mascot-star.png"
TROPHY = "rewards/reward-trophy.png"
CALENDAR = "icons/ui-calendar.png"
BANNER = "components/ui-banner-world.png"
WORLD = "backgrounds/world-background-16x9.png"
ALLOWED = frozenset(
    (*BADGES.values(), BRAND, WORDMARK, PROFILE, MASCOT, TROPHY, CALENDAR, BANNER, WORLD)
)
CSP = (
    "default-src 'none'; img-src data:; style-src 'unsafe-inline'; "
    "base-uri 'none'; form-action 'none'"
)


class AdventureArt:
    """Load exact pinned artwork; never silently fall back or fetch from the network."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = (DEFAULT_ROOT if root is None else root).resolve(strict=True)
        raw = (self.root / "manifest.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != MANIFEST_SHA256:
            raise ValueError("Adventure manifest hash mismatch")
        self.records = {item["path"]: item for item in json.loads(raw)["files"]}
        self._images: dict[str, str] = {}

    def image(self, path: str, *, css_class: str = "") -> str:
        """Embed unchanged PNG bytes, with intrinsic size and decorative semantics."""
        if path not in ALLOWED:
            raise ValueError("Unknown Adventure artwork")
        record = self.records[path]
        if path not in self._images:
            source = (self.root / path).resolve(strict=True)
            if not source.is_relative_to(self.root):
                raise ValueError("Adventure artwork outside library")
            raw = source.read_bytes()
            if len(raw) != record["bytes"] or hashlib.sha256(raw).hexdigest() != record["sha256"]:
                raise ValueError("Adventure artwork hash mismatch")
            self._images[path] = base64.b64encode(raw).decode("ascii")
        return (
            f'<img class="{escape(css_class, quote=True)}" data-asset="{path}" '
            f'width="{record["width"]}" height="{record["height"]}" alt="" aria-hidden="true" '
            f'src="data:image/png;base64,{self._images[path]}">'
        )

    def badge(self, rule_id: str) -> str:
        return self.image(BADGES[rule_id], css_class="badge-art")

    def brand(self) -> str:
        return (
            '<div class="brand-art" dir="ltr" aria-label="Konkeroo" role="img">'
            f"{self.image(BRAND, css_class='brand-mark')}"
            f"{self.image(WORDMARK, css_class='brand-wordmark')}</div>"
        )


SHARED_CSS = """
body{isolation:isolate;min-height:100vh}
.world-art{position:fixed;inset:0;width:100%;height:100%;object-fit:cover;
z-index:-1;opacity:.65;pointer-events:none}
@media(prefers-color-scheme:light){.world-art{opacity:.17}}
.brand-art{display:flex;gap:12px;align-items:center;width:fit-content;max-width:100%;
padding:7px 12px;border-radius:12px;background:#080e2a}
.brand-mark{width:56px;height:auto;flex-shrink:0}
.brand-wordmark{width:min(212px,45vw);height:auto;object-fit:contain}
.hero{position:relative;isolation:isolate;overflow:hidden;background:#171943;
color:#fff7d9;border:1px solid #aa86ed}
.hero:before,.hero:after{display:none}
.hero-banner{position:absolute;inset:0;width:100%;height:100%;object-fit:cover;
z-index:-1;opacity:.75;pointer-events:none}
.hero-copy{background:#101337e8;padding:14px 18px;border-radius:14px;min-width:0}
.hero-copy h1{color:#ffe098}
.hero-trophy{width:clamp(75px,13vw,160px);height:auto;object-fit:contain;flex-shrink:0}
.hero .mascot{min-width:0;flex:0 1 200px;margin-inline-start:auto}
.mascot img{display:block;width:100%;height:auto;object-fit:contain}
.badge-art{width:min(100%,150px);height:auto;object-fit:contain;
filter:drop-shadow(0 5px 5px #0007)}
.pending .badge-art{opacity:.68}
@media(max-width:600px){.hero-trophy{display:none}.hero .mascot{flex:0 1 95px}
.hero-copy{padding:10px;flex:1}.hero-copy h1{font-size:1.45rem}}
"""

GALLERY_CSS = """
.layout{grid-template-columns:minmax(170px,220px) minmax(0,1fr) minmax(215px,265px);
gap:16px}
.profile-art{display:block;width:min(100%,155px);height:auto;margin:0 auto 10px}
.profile-panel{text-align:center}
.card bdi,.side bdi{white-space:nowrap}
.side .goal{margin-bottom:20px}
.goal h2{display:flex;align-items:center;gap:9px}
.calendar-art{width:36px;height:auto;flex-shrink:0}
.card{background:var(--panel)}.card.earned{box-shadow:inset 0 0 24px #dca85515}
.hero{min-height:205px}
@media(max-width:1150px){.layout{grid-template-columns:minmax(0,1fr) minmax(215px,265px)}
.profile-panel{grid-column:1/-1;display:flex;align-items:center;gap:20px;text-align:start}
.profile-art{width:85px;margin:0}.profile-panel .summary{font-size:1.8rem}}
@media(max-width:850px){.layout{grid-template-columns:minmax(0,1fr)}
.side{grid-row:auto;grid-template-columns:repeat(2,minmax(0,1fr))}
.side .goal{margin:0}
.profile-panel{grid-column:auto}.hero{min-height:160px}}
@media(max-width:480px){.side{grid-template-columns:minmax(0,1fr)}
.profile-panel{gap:12px}.hero{min-height:130px}}
"""
