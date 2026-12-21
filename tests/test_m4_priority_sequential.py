from english_exam.m4_events import UnitMetadata
from english_exam.m4_priority_sequential import _seed_history, simulate


def _catalog():
    return {
        ("a" * 64, f"u{i}"): UnitMetadata(
            "a" * 64, f"u{i}", f"c{i}", "vocabulary", 1, "MEANING_RECALL", f"p{i}"
        )
        for i in range(4)
    }


def test_seed_histories_are_deterministic_and_scenario_specific():
    catalog = _catalog()
    a = _seed_history(catalog, 4, "overdue_backlog", 100_000, "b" * 64)
    b = _seed_history(catalog, 4, "overdue_backlog", 100_000, "b" * 64)
    assert a == b and len(a) == 1 and a[0].rating == "again"
    assert _seed_history(catalog, 4, "empty", 100_000, "b" * 64) == ()


def test_paired_policy_simulations_are_deterministic_and_report_separate_metrics():
    catalog = _catalog()
    features = {key: (2, 5) for key in catalog}
    initial = ()
    baseline = simulate(
        catalog, features, initial, snapshot="b" * 64, now=100_000, sessions=5, policy="adaptive_v1"
    )
    shadow = simulate(
        catalog,
        features,
        initial,
        snapshot="b" * 64,
        now=100_000,
        sessions=5,
        policy="lexical_range_shadow",
    )
    assert baseline == simulate(
        catalog, features, initial, snapshot="b" * 64, now=100_000, sessions=5, policy="adaptive_v1"
    )
    assert baseline["selected_due_reviews"] == shadow["selected_due_reviews"]
    assert baseline["unique_selected_units"] == shadow["unique_selected_units"]
    assert baseline["selected_new_units"] == 4
    assert "mean_due_backlog" in shadow
