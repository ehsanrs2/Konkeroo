"""Validate optional provisional novel-word probes for contextual review."""

from english_exam.m4_context_bank import TOKEN, _index, _span

VERSION = "context-transfer-probes-v1"
PENDING = "ASSISTANT_PROVISIONAL"


def _tokens(text):
    return {match.group().lower() for match in TOKEN.finditer(text)}


def validate_probes(bank, sidecar, bank_pin):
    """Return probes by exact unit identity; never infer or approve morphology."""
    if (
        sidecar["version"] != VERSION
        or sidecar["status"] != PENDING
        or sidecar["bank_sha256"] != bank_pin
        or sidecar["snapshot_sha256"] != bank["snapshot_sha256"]
    ):
        raise ValueError("Incompatible transfer sidecar")
    keys = ("artifact_sha256", "unit_id")
    lessons = _index(bank["lessons"], keys)
    probes = _index(sidecar["probes"], keys)
    if not probes or len(probes) != sidecar["probe_count"]:
        raise ValueError("Invalid probe count")
    exposed = {row["target"] for row in lessons.values()}
    for row in lessons.values():
        exposed.update(_tokens(row["study"]))
        exposed.update(_tokens(row["practice"]))
    seen = set()
    for key, probe in probes.items():
        row = lessons.get(key)
        if row is None or row["morphology_status"] != "reviewed_step":
            raise ValueError("Probe requires exact affix-linked lesson")
        step = row["morphology"]
        if (
            probe["origin"] != "AUTHORED_PROVISIONAL"
            or probe["studied_target"] != row["target"]
            or probe["pattern_id"] != step["id"]
            or probe["position"] != step["position"]
            or probe["affix"] != step["affix"]
            or probe["position"] not in ("prefix", "suffix")
        ):
            raise ValueError("Probe pattern mismatch")
        target, base, affix = (probe[name] for name in ("target", "base", "affix"))
        for part in (target, base, affix):
            if not isinstance(part, str) or not part.isascii() or not part.isalpha():
                raise ValueError("Expected simple alphabetic word parts")
            if part != part.lower():
                raise ValueError("Expected lowercase word parts")
        composed = affix + base if probe["position"] == "prefix" else base + affix
        if (
            target != composed
            or base == step["base"]
            or target in exposed
            or target in seen
        ):
            raise ValueError("Probe must use a distinct unexposed target and base")
        if _span(probe["sentence"], target) != probe["sentence_span"]:
            raise ValueError("Probe span mismatch")
        for field in ("meaning_fa", "translation_fa", "explanation_fa"):
            if not isinstance(probe[field], str) or not probe[field].strip():
                raise ValueError("Missing provisional probe feedback")
        seen.add(target)
    for probe in probes.values():
        other_targets = seen - {probe["target"]}
        if _tokens(probe["sentence"]) & other_targets:
            raise ValueError("Probe sentence exposes another probe target")
    return probes
