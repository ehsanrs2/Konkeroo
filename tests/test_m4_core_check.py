import hashlib
import json

import pytest

from english_exam import m4_core_check as core


def test_private_checkpoint_references(tmp_path, monkeypatch):
    def save(name, value):
        data = json.dumps(value).encode()
        (tmp_path / name).write_bytes(data)
        return hashlib.sha256(data).hexdigest()

    lesson = {"lesson_id": "draft", "headword": "sample"}
    report = {
        "ledger_sha256": save("oewn-affix-review-ledger-r1.json", {"lesson_drafts": [lesson]}),
        "profile_sha256": save("tatoeba-sense-profiles-r1-draft.json", {"draft": {}}),
        "candidates": [{"headword": "sample", "english": {"sentence_id": 1}}],
        "lesson_rankings": [{**lesson, "profile_present": True, "shortlist": [{"sentence_id": 1}]}],
    }
    name = "tatoeba-sense-evidence-r1.json"
    monkeypatch.setattr(core, "SENSE_PIN", save(name, report))
    assert core.knowledge_counts(tmp_path)["shortlisted_references"] == 1
    report["lesson_rankings"][0]["shortlist"][0]["sentence_id"] = 2
    new_pin = save(name, report)
    with pytest.raises(ValueError, match="Digest mismatch"):
        core.knowledge_counts(tmp_path)
    monkeypatch.setattr(core, "SENSE_PIN", new_pin)
    with pytest.raises(ValueError, match="candidate reference"):
        core.knowledge_counts(tmp_path)


def test_review_overlap_requires_exact_context_text():
    ranking = {
        "ledger_sha256": "ledger",
        "candidates": [{"headword": "sample", "english": {"sentence_id": 1, "text": "original"}}],
        "lesson_rankings": [
            {"headword": "sample", "lesson_id": "draft", "shortlist": [{"sentence_id": 1}]}
        ],
    }
    review = {
        "inputs": {"ledger_sha256": "ledger"},
        "reviews": [
            {
                "assistant_review": {"evaluated_lesson_id": "draft", "decision": decision},
                "source_candidate": {"english": {"sentence_id": 1, "text": text}},
            }
            for decision, text in (("RECOMMEND", "original"), ("REJECT", "edited"))
        ],
    }
    result = core.compare_review(ranking, ranking, review)
    assert result["review_overlap"]["both"] == {"RECOMMEND": 1}
    assert result["review_overlap"]["neither"] == {"REJECT": 1}
