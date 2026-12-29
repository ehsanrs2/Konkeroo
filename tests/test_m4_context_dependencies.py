import hashlib
import json
import sqlite3

import pytest

from english_exam import m4_context_dependencies as deps
from english_exam.m4_context_bank import bank as build_context_bank


def _digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _encoded(value) -> bytes:
    return (json.dumps(value, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode()


def _write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    data = _encoded(value) if not isinstance(value, bytes) else value
    path.write_bytes(data)
    return _digest(data)


@pytest.fixture
def synthetic(tmp_path):
    """Build the smallest pinned inputs that produce a valid context bank."""
    root = tmp_path / "private"
    (root / "contextual").mkdir(parents=True)
    (root / "lexical").mkdir()
    (root / "morphology").mkdir()
    content = root / "konkeroo_m4_sense_reviewed.sqlite3"
    con = sqlite3.connect(content)
    try:
        with con:
            con.executescript("""
                CREATE TABLE learning_unit (artifact_sha256 TEXT, unit_id TEXT,
                    knowledge_sha256 TEXT, concept_id TEXT, unit_type TEXT,
                    review_eligibility TEXT);
                INSERT INTO learning_unit VALUES ('a','u','k','c','MEANING_RECALL',
                    'PRIVATE_PILOT_ONLY');
                CREATE TABLE learning_unit_prompt AS
                    SELECT *, 'Meaning of refill?' AS prompt FROM learning_unit;
                CREATE TABLE language_concept (artifact_sha256 TEXT, concept_id TEXT,
                    label_en TEXT, meaning_fa TEXT, kind TEXT);
                INSERT INTO language_concept VALUES ('k','c','refill','پر کردن مجدد','vocabulary');
                CREATE TABLE concept_cluster_member (knowledge_sha256 TEXT, concept_id TEXT,
                    audit_sha256 TEXT, cluster_id TEXT);
                INSERT INTO concept_cluster_member VALUES ('k','c','audit','prior');
                CREATE TABLE sense_review_mapping (prior_audit_sha256 TEXT, prior_cluster_id TEXT,
                    review_sha256 TEXT, cluster_id TEXT);
                INSERT INTO sense_review_mapping VALUES ('audit','prior','review','cluster');
                CREATE TABLE exam_question (question_id TEXT, year INTEGER, question_number INTEGER,
                    stem TEXT, content_review_status TEXT);
                INSERT INTO exam_question VALUES ('q',1400,1,'Please refill the empty container.',
                    'OWNER_CONFIRMED_TRANSCRIPTION');
                CREATE TABLE exam_option (year INTEGER, question_number INTEGER,
                    position INTEGER, body TEXT);
                INSERT INTO exam_option VALUES (1400,1,1,'refill');
                CREATE TABLE question_concept (artifact_sha256 TEXT, concept_id TEXT,
                    question_id TEXT, source_kind TEXT, source_ref TEXT,
                    source_start INTEGER, source_end INTEGER, source_excerpt TEXT, derivation TEXT);
                INSERT INTO question_concept VALUES ('k','c','q','option','q:1',0,6,'refill',
                    'SOURCE_ANCHORED_CONCEPT');
                """)
    finally:
        con.close()
    content_pin = _digest(content.read_bytes())
    identity = {
        "artifact_sha256": "a",
        "unit_id": "u",
        "cluster_id": "cluster",
        "prompt_sha256": hashlib.sha256(b"Meaning of refill?").hexdigest(),
    }
    unit = {
        "version": "unit-lexical-candidates-v1",
        "snapshot_sha256": content_pin,
        "review_sha256": "review",
        "audit_sha256": "audit",
        "lexical_profile_sha256": "lex",
        "eligible_units": 1,
        "units": [
            {
                **identity,
                "status": "exact_label_candidate",
                "surface_features": {"token": "refill"},
            }
        ],
    }
    affix = {
        "version": "affix-candidates-v1",
        "snapshot_sha256": content_pin,
        "profile_sha256": "lex",
        "patterns": [
            {
                "id": "re-repeat",
                "position": "prefix",
                "affix": "re",
                "meaning_en": "again",
                "meaning_fa": "دوباره",
                "members": [{"form": "refill", "base": "fill"}],
            }
        ],
    }
    review = {
        "version": "context-lesson-review-v1",
        "status": "ASSISTANT_PROVISIONAL",
        "snapshot_sha256": content_pin,
        "unit_profile_sha256": None,
        "affix_profile_sha256": None,
        "lessons": [
            {
                **identity,
                "target": "refill",
                "meaning_fa": "پر کردن مجدد",
                "pos": "Verb",
                "source_question_id": "q",
                "source_ref": "q:1",
                "study": "Please refill the empty container.",
                "study_fa": "ظرف خالی را دوباره پر کنید.",
                "practice": "We must refill the tank tomorrow.",
                "practice_fa": "فردا باید مخزن را دوباره پر کنیم.",
                "origin": "AUTHORED_PROVISIONAL",
                "affix_pattern": "re-repeat",
                "morphology_status": "reviewed_step",
            }
        ],
    }
    unit_path = root / "lexical/konkeroo_unit_lexical_candidates_private_v1.json"
    affix_path = root / "morphology/konkeroo_affix_candidates_private_rebuild_r1.json"
    review_path = root / "contextual/konkeroo_context_lesson_review_private_rebuild_r1.json"
    review["unit_profile_sha256"] = _write(unit_path, unit)
    review["affix_profile_sha256"] = _write(affix_path, affix)
    review_pin = _write(review_path, review)
    expected = _encoded(
        build_context_bank(
            content,
            content_pin,
            unit_path,
            _digest(unit_path.read_bytes()),
            affix_path,
            _digest(affix_path.read_bytes()),
            review_path,
            review_pin,
        )
    )
    artifact = deps.DerivedArtifact(
        name="context_bank",
        path="contextual/konkeroo_context_lesson_bank_private_rebuild_r1.json",
        sha256=_digest(expected),
        inputs=(
            ("content", deps.SourcePin(("konkeroo_m4_sense_reviewed.sqlite3",), content_pin)),
            (
                "unit_profile",
                deps.SourcePin(
                    ("lexical/konkeroo_unit_lexical_candidates_private_v1.json",),
                    _digest(unit_path.read_bytes()),
                ),
            ),
            (
                "affix_profile",
                deps.SourcePin(
                    ("morphology/konkeroo_affix_candidates_private_rebuild_r1.json",),
                    _digest(affix_path.read_bytes()),
                ),
            ),
            (
                "context_review",
                deps.SourcePin(
                    ("contextual/konkeroo_context_lesson_review_private_rebuild_r1.json",),
                    review_pin,
                ),
            ),
        ),
        build=deps._build_context_bank,
    )
    return root, artifact, expected, content


def test_registry_pins_match_published_context_resources():
    from english_exam.m4_context_catalog import RESOURCES

    published = {
        "context_bank": RESOURCES["bank"],
        "context_followup": RESOURCES["followup"],
        "context_transfer": RESOURCES["transfer"],
    }
    registered = {artifact.name: artifact for artifact in deps.ARTIFACTS}
    for name, (filename, pin) in published.items():
        assert registered[name].path.split("/")[-1] == filename
        assert registered[name].sha256 == pin
    assert registered["context_bank"].build is not None
    assert registered["context_followup"].build is None
    assert registered["context_transfer"].build is None


def test_missing_bank_is_reconstructed_byte_identically(synthetic, monkeypatch):
    root, artifact, expected, content = synthetic
    before = content.read_bytes()
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    report = deps.resolve(root, root)
    assert report["status"] == "RESOLVED"
    assert report["artifacts"][0]["state"] == "RECONSTRUCTED"
    target = root / artifact.path
    assert target.read_bytes() == expected
    assert target.stat().st_mode & 0o777 == 0o600
    assert content.read_bytes() == before
    again = deps.resolve(root, root)
    assert again["artifacts"][0]["state"] == "PRESENT"
    assert target.read_bytes() == expected


def test_missing_source_pin_fails_closed_without_writes(synthetic, monkeypatch):
    root, artifact, _, content = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    content.unlink()
    with pytest.raises(ValueError, match="Missing source pin"):
        deps.resolve(root, root)
    assert not (root / artifact.path).exists()


def test_mismatched_source_pin_fails_closed(synthetic, monkeypatch):
    root, artifact, _, content = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    content.write_bytes(content.read_bytes() + b"tampered")
    with pytest.raises(ValueError, match="Source pin mismatch"):
        deps.resolve(root, root)
    assert not (root / artifact.path).exists()


def test_existing_artifact_still_validates_source_pins(synthetic, monkeypatch):
    root, artifact, expected, content = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    target = root / artifact.path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(expected)
    content.write_bytes(content.read_bytes() + b"tampered")
    with pytest.raises(ValueError, match="Source pin mismatch"):
        deps.resolve(root, root)
    assert target.read_bytes() == expected


def test_conflicting_historical_file_is_preserved(synthetic, monkeypatch):
    root, artifact, _, _ = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    target = root / artifact.path
    target.write_bytes(b"historical bytes")
    with pytest.raises(ValueError, match="Historical artifact mismatch"):
        deps.resolve(root, root)
    assert target.read_bytes() == b"historical bytes"


def test_reconstruction_byte_mismatch_fails_closed(synthetic, monkeypatch):
    root, artifact, _, _ = synthetic
    wrong = deps.DerivedArtifact(
        artifact.name, artifact.path, "0" * 64, artifact.inputs, artifact.build
    )
    monkeypatch.setattr(deps, "ARTIFACTS", (wrong,))
    with pytest.raises(ValueError, match="Reconstruction byte comparison failed"):
        deps.resolve(root, root)
    assert not (root / artifact.path).exists()


def test_versioned_output_preserves_existing_bytes(synthetic, monkeypatch, tmp_path):
    root, artifact, expected, _ = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    output = tmp_path / "out"
    base = output / artifact.path
    base.parent.mkdir(parents=True)
    base.write_bytes(b"existing different revision")
    report = deps.resolve(root, output)
    entry = report["artifacts"][0]
    assert entry["state"] == "RECONSTRUCTED"
    assert entry["output"].endswith("-r2.json")
    assert base.read_bytes() == b"existing different revision"
    assert (output / entry["output"]).read_bytes() == expected
    reused = deps.resolve(root, output)
    assert reused["artifacts"][0]["state"] == "REUSED"
    assert reused["artifacts"][0]["output"] == entry["output"]


def test_authored_missing_artifact_blocks_pending_writes(synthetic, monkeypatch):
    root, artifact, _, _ = synthetic
    authored = deps.DerivedArtifact(
        name="context_followup",
        path="contextual/konkeroo_context_followup_private_rebuild_r1.json",
        sha256="1" * 64,
        inputs=(("bank", deps.SourcePin((artifact.path,), artifact.sha256)),),
        build=None,
        kind="authored",
    )
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact, authored))
    with pytest.raises(ValueError, match="Missing authored contextual input"):
        deps.resolve(root, root)
    assert not (root / artifact.path).exists()


def test_missing_authored_artifact_fails_closed(synthetic, monkeypatch):
    root, artifact, _, _ = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    deps.resolve(root, root)
    authored = deps.DerivedArtifact(
        name="context_transfer",
        path="contextual/konkeroo_context_transfer_private_rebuild_r1.json",
        sha256="2" * 64,
        inputs=(("bank", deps.SourcePin((artifact.path,), artifact.sha256)),),
        build=None,
        kind="authored",
    )
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact, authored))
    with pytest.raises(ValueError, match="Missing authored contextual input"):
        deps.resolve(root, root)


def test_registry_declares_immutable_authored_and_derived_kinds():
    registered = {artifact.name: artifact for artifact in deps.ARTIFACTS}
    assert registered["affix_profile"].kind == "derived"
    assert registered["context_bank"].kind == "derived"
    assert registered["context_followup"].kind == "authored"
    assert registered["context_transfer"].kind == "authored"
    assert registered["context_bank"].inputs[0][1].kind == "immutable"
    assert registered["context_bank"].inputs[1][1].kind == "derived"
    assert registered["context_bank"].inputs[3][1].kind == "authored"


def test_rejects_dependency_cycle(tmp_path):
    root = tmp_path / "private"
    root.mkdir()
    a = deps.DerivedArtifact(
        "a",
        "derived/a.json",
        _digest(b"a"),
        (("b", deps.SourcePin(("derived/b.json",), _digest(b"b"), "derived")),),
        lambda inputs: b"a",
    )
    b = deps.DerivedArtifact(
        "b",
        "derived/b.json",
        _digest(b"b"),
        (("a", deps.SourcePin(("derived/a.json",), _digest(b"a"), "derived")),),
        lambda inputs: b"b",
    )
    with pytest.raises(ValueError, match=r"Dependency cycle: a -> b -> a"):
        deps.resolve(root, root, artifacts=(a, b))
    assert not (root / a.path).exists()
    assert not (root / b.path).exists()


def test_rebuild_recovers_after_interruption(tmp_path, monkeypatch):
    root = tmp_path / "private"
    root.mkdir()
    source = root / "source.bin"
    source.write_bytes(b"source")
    source_pin = _digest(source.read_bytes())
    intermediate = deps.DerivedArtifact(
        "intermediate",
        "derived/intermediate.json",
        _digest(b"middle"),
        (("source", deps.SourcePin(("source.bin",), source_pin)),),
        lambda inputs: b"middle",
    )
    final = deps.DerivedArtifact(
        "final",
        "derived/final.json",
        _digest(b"final"),
        (("intermediate", deps.SourcePin((intermediate.path,), intermediate.sha256, "derived")),),
        lambda inputs: b"final",
    )
    original = deps.write_versioned
    writes = 0

    def interrupt_before_second_write(base, payload):
        nonlocal writes
        writes += 1
        if writes == 2:
            raise RuntimeError("simulated interruption")
        return original(base, payload)

    monkeypatch.setattr(deps, "write_versioned", interrupt_before_second_write)
    with pytest.raises(RuntimeError, match="simulated interruption"):
        deps.resolve(root, root, artifacts=(final, intermediate))
    assert (root / intermediate.path).read_bytes() == b"middle"
    assert not (root / final.path).exists()

    monkeypatch.setattr(deps, "write_versioned", original)
    report = deps.resolve(root, root, artifacts=(final, intermediate))
    assert [entry["state"] for entry in report["artifacts"]] == ["RECONSTRUCTED", "PRESENT"]
    assert (root / final.path).read_bytes() == b"final"


def test_rebuilds_missing_dependencies_in_topological_order(tmp_path):
    root = tmp_path / "private"
    root.mkdir()
    source = root / "source.bin"
    source.write_bytes(b"source")
    source_pin = _digest(source.read_bytes())
    intermediate = deps.DerivedArtifact(
        name="intermediate",
        path="derived/intermediate.json",
        sha256=_digest(b"middle"),
        inputs=(("source", deps.SourcePin(("source.bin",), source_pin)),),
        build=lambda inputs: b"middle",
    )
    final = deps.DerivedArtifact(
        name="final",
        path="derived/final.json",
        sha256=_digest(b"final"),
        inputs=(
            (
                "intermediate",
                deps.SourcePin((intermediate.path,), intermediate.sha256),
            ),
        ),
        build=lambda inputs: b"final",
    )
    report = deps.resolve(root, root, artifacts=(final, intermediate))
    assert [entry["state"] for entry in report["artifacts"]] == [
        "RECONSTRUCTED",
        "RECONSTRUCTED",
    ]
    assert (root / final.path).read_bytes() == b"final"
    assert (root / intermediate.path).read_bytes() == b"middle"


def test_cli_reports_and_never_leaks_content(synthetic, monkeypatch, capsys):
    root, artifact, _, _ = synthetic
    monkeypatch.setattr(deps, "ARTIFACTS", (artifact,))
    assert deps.main(["--root", str(root)]) == 0
    captured = capsys.readouterr()
    output = json.loads(captured.out)
    assert output["status"] == "RESOLVED"
    assert output["registry"] == {
        "artifact_count": 1,
        "cycle_check": "passed",
        "kinds": {"authored": 0, "derived": 1, "immutable": 0},
    }
    assert "refill" not in captured.out
    (root / artifact.path).unlink()
    (root / "konkeroo_m4_sense_reviewed.sqlite3").unlink()
    assert deps.main(["--root", str(root)]) == 1
    err = capsys.readouterr().err
    assert str(root) not in err
