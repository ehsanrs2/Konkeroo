"""Read-only comparison of current lexical priority candidates with adaptive-v1."""

from collections import Counter

from english_exam.m4_adaptive import _queue_from_history, _validate_queue_inputs
from english_exam.m4_context_bank import _index, _load

VERSION = "lexical-range-shadow-v1"
MAX_WINDOW = 40
MISSING = {"outside_scope", "non_surface_label", "unobserved_surface", "ambiguous_or_unlinked"}


def _features(profile, catalog, snapshot, review, audit):
    if (
        profile["version"] != "unit-lexical-candidates-v1"
        or profile["snapshot_sha256"] != snapshot
        or profile["review_sha256"] != review
        or profile["audit_sha256"] != audit
    ):
        raise ValueError("Incompatible lexical profile")
    rows = _index(profile["units"], ("artifact_sha256", "unit_id"))
    if rows.keys() != catalog.keys() or len(rows) != profile["eligible_units"]:
        raise ValueError("Incomplete eligible profile coverage")
    counts = Counter()
    result = {}
    for key, item in catalog.items():
        row = rows[key]
        fields = ("cluster_id", "kind", "unit_type", "prompt_sha256", "source_count")
        if any(row[field] != getattr(item, field) for field in fields):
            raise ValueError("Unit metadata mismatch")
        status = row["status"]
        counts[status] += 1
        feature = row["surface_features"]
        if status in MISSING and feature is None:
            continue
        if (
            status != "exact_label_candidate"
            or item.kind != "vocabulary"
            or item.unit_type != "MEANING_RECALL"
            or not isinstance(feature, dict)
            or feature["category"] != "content_candidate"
            or feature["candidate_clusters"] != [item.cluster_id]
        ):
            raise ValueError("Invalid lexical feature link")
        count = feature["count"]
        years = feature["year_counts"]
        if (
            type(count) is not int
            or count <= 0
            or not isinstance(years, dict)
            or not years
            or any(type(value) is not int or value <= 0 for value in years.values())
            or sum(years.values()) != count
        ):
            raise ValueError("Invalid surface distribution")
        result[key] = (len(years), count)
    if dict(counts) != profile["status_counts"]:
        raise ValueError("Inconsistent lexical status counts")
    return result


def _reorder(candidates, difficulty, features, window):
    """Permute mapped slots only, inside equal difficulty and bounded prefix."""
    ordered = list(candidates)
    groups = {}
    for index, item in enumerate(ordered[:window]):
        if item.key in features:
            groups.setdefault(difficulty.get(item.cluster_id, 0), []).append(index)
    for indices in groups.values():
        ranked = sorted(
            (ordered[index] for index in indices),
            key=lambda item: (-features[item.key][0], -features[item.key][1]),
        )
        for index, item in zip(indices, ranked, strict=True):
            ordered[index] = item
    return ordered


def compare(
    store,
    learner_id,
    now,
    *,
    profile_path,
    profile_sha256,
    review_sha256,
    audit_sha256,
    due_limit,
    new_limit,
    window=MAX_WINDOW,
):
    """Capture history once; return both selections, without adopting candidate policy."""
    _validate_queue_inputs(now, due_limit, new_limit)
    if type(window) is not int or not 0 <= window <= MAX_WINDOW:
        raise ValueError("Invalid shadow window")
    profile = _load(profile_path, profile_sha256)
    catalog = {item.key: item for item in store.adaptive_catalog(review_sha256, audit_sha256)}
    events = tuple(store.history(learner_id))
    snapshot = store.snapshot_sha256
    features = _features(profile, catalog, snapshot, review_sha256, audit_sha256)

    def project(order=None):
        return _queue_from_history(
            catalog,
            events,
            learner_id,
            snapshot,
            now,
            review_sha256=review_sha256,
            audit_sha256=audit_sha256,
            due_limit=due_limit,
            new_limit=new_limit,
            candidate_order=order,
        )

    baseline = project()
    candidate = project(lambda items, difficulty: _reorder(items, difficulty, features, window))
    if (
        baseline.due != candidate.due
        or baseline.progress != candidate.progress
        or baseline.by_kind != candidate.by_kind
    ):
        raise RuntimeError("Shadow comparison changed due or progress state")
    old = [item.key for item in baseline.new]
    new = [item.key for item in candidate.new]
    return {
        "version": VERSION,
        "status": "SHADOW_ONLY",
        "snapshot_sha256": snapshot,
        "profile_sha256": profile_sha256,
        "review_sha256": review_sha256,
        "audit_sha256": audit_sha256,
        "now": now,
        "due_limit": due_limit,
        "new_limit": new_limit,
        "window": window,
        "event_count": len(events),
        "due_count": len(baseline.due),
        "baseline_new": old,
        "candidate_new": new,
        "shared_new_count": len(set(old) & set(new)),
        "baseline_mapped_count": sum(key in features for key in old),
        "candidate_mapped_count": sum(key in features for key in new),
        "same_order": old == new,
    }
