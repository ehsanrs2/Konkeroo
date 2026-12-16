from english_exam.m4_tatoeba_pedagogical_ranker import rank_lessons


def _candidate(ident, text):
    return {"headword": "rebuild", "english": {"sentence_id": ident, "text": text}}


def test_diversity_penalty_prefers_different_context_after_first_choice():
    ledger = {
        "lesson_drafts": [
            {
                "headword": "rebuild",
                "lesson_id": "lesson-1",
                "study_en": "They rebuild the bridge after a flood.",
                "practice_en": "They rebuild the road after a storm.",
            }
        ]
    }
    candidates = [
        _candidate(1, "They rebuild the bridge after a flood."),
        _candidate(2, "They rebuild the bridge after a flood!"),
        _candidate(3, "They rebuild the road after a storm."),
    ]
    rankings, retained = rank_lessons(ledger, candidates, 3)
    shortlist = rankings[0]["shortlist"]
    assert [row["sentence_id"] for row in shortlist] == [1, 3, 2]
    assert shortlist[2]["diversity_penalty"] == 30
    assert shortlist[2]["sense_status"] == "UNVERIFIED_CONTEXT_PROXY_ONLY"
    assert retained == {("rebuild", 1), ("rebuild", 2), ("rebuild", 3)}
    assert (rankings, retained) == rank_lessons(ledger, list(reversed(candidates)), 3)
