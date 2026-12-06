from types import SimpleNamespace

import pytest

from english_exam.m4_shadow_evaluation import NOW, _plan, _summary


def test_scripted_scenarios():
    catalog = [SimpleNamespace(key=("a", str(i)), cluster_id=str(i // 2)) for i in range(30)]
    assert not _plan(catalog, "fresh")
    mixed = _plan(catalog, "mixed")
    assert len(mixed) == 12
    assert {rating for _, rating, _ in mixed} == {"again", "hard", "good", "easy"}
    weak = _plan(catalog, "weak_cluster")
    assert len(weak) == 1 and weak[0][1:] == ("again", NOW)
    backlog = _plan(catalog, "overdue_backlog")
    assert len(backlog) == 24
    assert all(row[1:] == ("again", NOW - 600) for row in backlog)
    assert not _plan(catalog[:1], "weak_cluster")
    with pytest.raises(ValueError):
        _plan(catalog, "unknown")


def _result():
    return {
        "baseline_new": [("a", "one"), ("a", "two")],
        "candidate_new": [("a", "two"), ("a", "three")],
        "baseline_mapped_count": 1,
        "candidate_mapped_count": 2,
        "due_count": 1,
        "due_limit": 2,
        "new_limit": 2,
        "window": 10,
    }


def test_summary_is_aggregate():
    summary = _summary(_result())
    assert summary["shared_new_count"] == 1
    assert summary["union_new_count"] == 3
    assert summary["added_count"] == summary["removed_count"] == 1
    assert not summary["same_members"]
    assert not summary["same_order"]
    assert "baseline_new" not in summary


@pytest.mark.parametrize("field,value", [("window", 0), ("new_limit", 1), ("due_limit", 0)])
def test_summary_rejects_broken_invariants(field, value):
    result = _result()
    result[field] = value
    with pytest.raises(ValueError):
        _summary(result)


def test_reordering_without_membership_change():
    result = _result()
    result["candidate_new"] = list(reversed(result["baseline_new"]))
    summary = _summary(result)
    assert summary["same_members"]
    assert not summary["same_order"]
    assert summary["added_count"] == 0


def test_full_matrix_against_existing_synthetic_catalog(tmp_path):
    import hashlib
    import json

    from test_m4_adaptive import C, R, _content, _shadow_profile

    from english_exam.m4_events import LearnerEventStore
    from english_exam.m4_shadow_evaluation import evaluate

    content = tmp_path / "content.db"
    content_pin = _content(content)
    store = LearnerEventStore(content, content_pin, tmp_path / "fixture.db")
    try:
        profile = _shadow_profile(store)
    finally:
        store.close()
    path = tmp_path / "profile.json"
    path.write_text(json.dumps(profile), encoding="utf-8")
    pin = hashlib.sha256(path.read_bytes()).hexdigest()
    report = evaluate(content, content_pin, path, pin, R, C)
    assert len(report["scenarios"]) == 4
    assert sum(len(scenario["cases"]) for scenario in report["scenarios"]) == 48
    assert report["scenarios"][0]["scripted_events"] == 0
    controls = [
        case
        for scenario in report["scenarios"]
        for case in scenario["cases"]
        if case["window"] == 0
    ]
    assert all(case["same_order"] for case in controls)
    assert hashlib.sha256(content.read_bytes()).hexdigest() == content_pin
    assert evaluate(content, content_pin, path, pin, R, C) == report
