from english_exam.m4_events import UnitMetadata
from english_exam.m4_unit_priority_benchmark import rank_order, train_signals


def test_training_signals_exclude_heldout_and_future_years():
    questions = [
        {"question_id": "old", "year": 1399},
        {"question_id": "heldout", "year": 1402},
        {"question_id": "future", "year": 1404},
    ]
    feature = {
        "token": "sample",
        "year_counts": {"1399": 2, "1402": 100, "1404": 9999},
    }
    result = train_signals(questions, feature, 1402)
    assert result == {
        "source_question_count": 1,
        "source_year_count": 1,
        "lexical_occurrences": 2,
        "lexical_year_count": 1,
    }
    changed_future = [questions[0], questions[1], {"question_id": "other", "year": 1405}]
    changed_feature = {"token": "sample", "year_counts": {"1399": 2, "1405": 1_000_000}}
    assert train_signals(changed_future, changed_feature, 1402) == result


def test_rank_order_uses_only_training_signals_and_stable_identity_ties():
    first = UnitMetadata("a" * 64, "one", "c1", "vocabulary", 5, "MEANING_RECALL", "p1")
    second = UnitMetadata("a" * 64, "two", "c2", "vocabulary", 999, "MEANING_RECALL", "p2")
    signals = {
        first.key: {
            "source_question_count": 2,
            "source_year_count": 1,
            "lexical_occurrences": 1,
            "lexical_year_count": 1,
        },
        second.key: {
            "source_question_count": 1,
            "source_year_count": 1,
            "lexical_occurrences": 8,
            "lexical_year_count": 2,
        },
    }
    assert rank_order([second, first], signals, "source_anchor_count") == [first, second]
    assert rank_order([first, second], signals, "lexical_range") == [second, first]
