from english_exam.m4_tatoeba_sense_ranker import evidence, rank_senses


def test_evidence():
    positive = ["program execution"]
    competing = ["public execution"]
    assert evidence("Program execution ended.", positive, competing)["status"] == "SUPPORT_ONLY"
    assert evidence("Public execution ended.", positive, competing)["status"] == "COMPETING"
    assert evidence("Execution ended.", positive, competing)["status"] == "INSUFFICIENT"
    assert (
        evidence("Program execution and public execution.", positive, competing)["status"]
        == "CONFLICT"
    )


def test_rank_senses_abstains_without_profile():
    lesson = {
        "lesson_id": "a",
        "headword": "execution",
        "study_en": "Program execution is complete.",
        "practice_en": "Program execution takes time.",
    }
    ledger = {"lesson_drafts": [lesson, {**lesson, "lesson_id": "b"}]}
    candidates = [
        {
            "headword": "execution",
            "english": {"sentence_id": 1, "text": "Public execution was prohibited."},
        },
        {
            "headword": "execution",
            "english": {"sentence_id": 2, "text": "Program execution takes time."},
        },
    ]
    profiles = {"a": {"positive": ["program execution"], "competing": ["public execution"]}}
    rankings, retained = rank_senses(ledger, candidates, profiles, 5)
    assert retained == {("execution", 2)}
    assert rankings[0]["shortlist_count"] == 1
    assert rankings[1]["shortlist_count"] == 0
    assert rankings[0]["selected_sense_id"] is None
