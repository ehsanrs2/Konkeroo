from dataclasses import asdict, replace

import pytest

from english_exam.m4_assessment import (
    AnswerRubric,
    Choice,
    RetrievalSession,
    normalize_fa,
)


@pytest.fixture
def rubric():
    # Authored synthetic Persian examples, not exam-derived material.
    return AnswerRubric(
        "a" * 64,
        "synthetic-unit",
        ("خوش‌قول", "پایبند به قول"),
        ("بدقول", "بی‌نظم", "خاموش"),
        (
            Choice("a", "بدقول"),
            Choice("b", "خوش قول"),
            Choice("c", "بی‌نظم"),
            Choice("d", "خاموش"),
        ),
        "b",
    )


@pytest.mark.parametrize(
    "response", ["خوش‌قول", "خوش قول", " خوش  قول  ", "خوش قول!", "پايبند به قول"]
)
def test_orthography_and_reviewed_aliases(rubric, response):
    assert rubric.compare(response) == "matched"


def test_normalization_keeps_boundaries_and_negation():
    assert normalize_fa("كیف") == "کیف"
    assert normalize_fa("بی‌نظم") == "بی نظم"
    assert normalize_fa("نا منظم") != normalize_fa("نامنظم")
    assert normalize_fa("منظم نیست") != normalize_fa("منظم")
    assert normalize_fa("الف، ب") == "الف، ب"
    assert normalize_fa(normalize_fa("خوش قول . .")) == "خوش قول"


@pytest.mark.parametrize(
    "response", ["خوشقول", "خوش قول نیست", "خوش قول، بدقول", "وفادار", "خوش قول یا بدقول"]
)
def test_unknown_is_not_accepted_or_declared_wrong(rubric, response):
    assert rubric.compare(response) == "unknown"


@pytest.mark.parametrize("response", ["بدقول", "بی نظم", "خاموش."])
def test_explicit_incorrect_aliases(rubric, response):
    assert rubric.compare(response) == "known_incorrect"


@pytest.mark.parametrize("response", ["", "  ", "؟", "\u200c"])
def test_empty_is_not_a_typed_attempt(rubric, response):
    with pytest.raises(ValueError, match="Empty response"):
        rubric.compare(response)


def test_rubric_is_revision_pinned(rubric):
    assert len(rubric.sha256) == 64
    assert replace(rubric).sha256 == rubric.sha256
    assert replace(rubric, unit_id="other").sha256 != rubric.sha256
    assert replace(rubric, accepted=("خوش‌قول",)).sha256 != rubric.sha256
    assert replace(rubric, choices=rubric.choices[::-1]).sha256 != rubric.sha256


@pytest.mark.parametrize(
    "updates",
    [
        {"accepted": ()},
        {"accepted": (" ",)},
        {"known_incorrect": ("خوش قول",)},
        {"correct_choice_id": "a"},
        {"correct_choice_id": None},
        {"choices": ()},
        {"artifact_sha256": "bad"},
        {"unit_id": ""},
    ],
)
def test_invalid_rubric_fails_closed(rubric, updates):
    with pytest.raises(ValueError):
        replace(rubric, **updates)


def test_unreviewed_or_duplicate_distractors_are_rejected(rubric):
    with pytest.raises(ValueError, match="explicitly reviewed"):
        replace(rubric, choices=(*rubric.choices[:3], Choice("d", "ناشناخته")))
    with pytest.raises(ValueError, match="ambiguous choices"):
        replace(rubric, choices=(*rubric.choices[:3], Choice("d", "بی نظم")))


def test_unaided_typed_evidence_is_separate_from_rating(rubric):
    session = RetrievalSession(rubric)
    session.attempt("typed", "خوش قول")
    aliases, match, choice = session.reveal()
    assert aliases == rubric.accepted
    assert match == "matched"
    assert choice == "not_shown"
    evidence = session.assess("hard")
    assert evidence.attempt_mode == "typed"
    assert evidence.typed_match == "matched"
    assert evidence.self_rating == "hard"
    assert evidence.rubric_sha256 == rubric.sha256
    assert "خوش قول" not in asdict(evidence).values()


def test_assisted_success_does_not_replace_initial_result(rubric):
    session = RetrievalSession(rubric)
    session.attempt("typed", "ناشناخته")
    assert session.show_choices() == rubric.choices
    session.choose("b")
    assert session.reveal()[1:] == ("unknown", "correct")
    evidence = session.assess("easy")
    assert evidence.typed_match == "unknown"
    assert evidence.choice_outcome == "correct"
    assert evidence.self_rating == "easy"


@pytest.mark.parametrize("mode", ["mental", "abstained"])
def test_untyped_attempt_is_never_an_automatic_match(rubric, mode):
    session = RetrievalSession(rubric)
    session.attempt(mode)
    assert session.reveal()[1] is None
    assert session.assess("good").typed_match is None


@pytest.mark.parametrize(("choice", "outcome"), [("a", "incorrect"), (None, "abstained")])
def test_other_assisted_outcomes(rubric, choice, outcome):
    session = RetrievalSession(rubric)
    session.attempt("abstained")
    session.show_choices()
    session.choose(choice)
    assert session.reveal()[2] == outcome
    assert session.assess("again").choice_outcome == outcome


def test_order_and_invalid_input(rubric):
    session = RetrievalSession(rubric)
    with pytest.raises(ValueError, match="fixed unaided attempt"):
        session.show_choices()
    with pytest.raises(ValueError, match="Feedback requires"):
        session.reveal()
    with pytest.raises(ValueError, match="Assessment requires"):
        session.assess("good")
    with pytest.raises(ValueError, match="Typed response required"):
        session.attempt("typed")
    with pytest.raises(ValueError, match="Only typed attempts"):
        session.attempt("mental", "text")
    session.attempt("mental")
    session.show_choices()
    with pytest.raises(ValueError, match="Attempt already fixed"):
        session.attempt("typed", "خوش قول")
    with pytest.raises(ValueError, match="pending choice"):
        session.reveal()
    with pytest.raises(ValueError, match="Unknown choice"):
        session.choose("missing")
    session.choose("b")
    with pytest.raises(ValueError, match="awaiting a selection"):
        session.choose("a")
    session.reveal()
    with pytest.raises(ValueError, match="Invalid self-assessment"):
        session.assess("invalid")
    session.assess("good")
    with pytest.raises(ValueError, match="Assessment requires"):
        session.assess("good")


def test_choices_are_optional_and_not_generated(rubric):
    session = RetrievalSession(replace(rubric, choices=(), correct_choice_id=None))
    session.attempt("mental")
    with pytest.raises(ValueError, match="No reviewed choices"):
        session.show_choices()
    session.reveal()
    assert session.assess("good").choice_outcome == "not_shown"
