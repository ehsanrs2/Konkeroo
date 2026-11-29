"""Versioned Persian answer comparison and transient retrieval evidence."""

import hashlib
import json
import unicodedata
from dataclasses import dataclass
from typing import Literal

NORMALIZATION_VERSION = "fa-v1"
EVIDENCE_VERSION = "retrieval-v1"
Mode = Literal["mental", "typed", "abstained"]
Match = Literal["matched", "known_incorrect", "unknown"]
ChoiceOutcome = Literal["not_shown", "correct", "incorrect", "abstained"]
Rating = Literal["again", "hard", "good", "easy"]


def normalize_fa(text: str) -> str:
    """Normalize orthography, not semantics; keep word boundaries and negation."""
    if not isinstance(text, str):
        raise ValueError("Expected text")
    text = unicodedata.normalize("NFC", text).translate(
        str.maketrans({"ي": "ی", "ك": "ک", "\u200c": " "})
    )
    return " ".join(text.split()).rstrip(" .!؟?")


@dataclass(frozen=True)
class Choice:
    choice_id: str
    text: str


@dataclass(frozen=True)
class AnswerRubric:
    """Explicit, sense-specific aliases supplied by a reviewed content author.

    This class checks consistency, not the semantic correctness of author input.
    No alias is inferred from feedback, a learner response, or a similarity score.
    """

    artifact_sha256: str
    unit_id: str
    accepted: tuple[str, ...]
    known_incorrect: tuple[str, ...] = ()
    choices: tuple[Choice, ...] = ()
    correct_choice_id: str | None = None

    def __post_init__(self) -> None:
        if (
            not isinstance(self.artifact_sha256, str)
            or len(self.artifact_sha256) != 64
            or any(char not in "0123456789abcdef" for char in self.artifact_sha256)
        ):
            raise ValueError("Invalid unit revision digest")
        if not isinstance(self.unit_id, str) or not self.unit_id.strip():
            raise ValueError("Invalid unit identity")
        if not all(
            isinstance(group, tuple)
            for group in (self.accepted, self.known_incorrect, self.choices)
        ):
            raise ValueError("Rubric collections must be immutable tuples")
        accepted = {normalize_fa(alias) for alias in self.accepted}
        rejected = {normalize_fa(alias) for alias in self.known_incorrect}
        if not accepted or "" in accepted or "" in rejected or accepted & rejected:
            raise ValueError("Empty or contradictory answer aliases")
        if not self.choices:
            if self.correct_choice_id is not None:
                raise ValueError("Correct choice without choices")
            return
        if len(self.choices) != 4 or any(not isinstance(choice, Choice) for choice in self.choices):
            raise ValueError("Expected four reviewed choices")
        if any(
            not isinstance(choice.choice_id, str) or not choice.choice_id.strip()
            for choice in self.choices
        ):
            raise ValueError("Invalid choice identity")
        ids = {choice.choice_id for choice in self.choices}
        labels = {normalize_fa(choice.text) for choice in self.choices}
        if len(ids) != 4 or len(labels) != 4 or "" in labels or self.correct_choice_id not in ids:
            raise ValueError("Invalid or ambiguous choices")
        for choice in self.choices:
            label = normalize_fa(choice.text)
            if choice.choice_id == self.correct_choice_id:
                if label not in accepted:
                    raise ValueError("Correct choice must match an accepted alias")
            elif label not in rejected:
                raise ValueError("Distractors must be explicitly reviewed as incorrect")

    @property
    def sha256(self) -> str:
        """Pin exact aliases, choice order, unit and normalization version."""
        payload = {
            "normalization": NORMALIZATION_VERSION,
            "artifact_sha256": self.artifact_sha256,
            "unit_id": self.unit_id,
            "accepted": self.accepted,
            "known_incorrect": self.known_incorrect,
            "choices": [(choice.choice_id, choice.text) for choice in self.choices],
            "correct_choice_id": self.correct_choice_id,
        }
        encoded = json.dumps(payload, ensure_ascii=False, sort_keys=True).encode("utf-8")
        return hashlib.sha256(encoded).hexdigest()

    def compare(self, response: str) -> Match:
        key = normalize_fa(response)
        if not key:
            raise ValueError("Empty response; record an abstention instead")
        if key in {normalize_fa(alias) for alias in self.accepted}:
            return "matched"
        if key in {normalize_fa(alias) for alias in self.known_incorrect}:
            return "known_incorrect"
        return "unknown"


@dataclass(frozen=True)
class RetrievalEvidence:
    version: str
    artifact_sha256: str
    unit_id: str
    rubric_sha256: str
    attempt_mode: Mode
    typed_match: Match | None
    choice_outcome: ChoiceOutcome
    self_rating: Rating


class RetrievalSession:
    """In-memory stepwise practice protocol, independent of persistence/scheduling.

    A typed response is classified before options can be shown, but its result
    is withheld until feedback. Neither raw text nor a mastery estimate is kept.
    Callers must supply an eligible, reviewed rubric; this is not a gate or DB API.
    """

    def __init__(self, rubric: AnswerRubric):
        self._rubric = rubric
        self._phase = "presented"
        self._mode: Mode | None = None
        self._match: Match | None = None
        self._choice: ChoiceOutcome = "not_shown"

    def attempt(self, mode: Mode, response: str | None = None) -> None:
        if self._phase != "presented":
            raise ValueError("Attempt already fixed")
        if mode not in ("mental", "typed", "abstained"):
            raise ValueError("Invalid attempt mode")
        if mode == "typed":
            if response is None:
                raise ValueError("Typed response required")
            self._match = self._rubric.compare(response)
        elif response is not None:
            raise ValueError("Only typed attempts accept text")
        self._mode = mode
        self._phase = "attempted"

    def show_choices(self) -> tuple[Choice, ...]:
        if self._phase != "attempted":
            raise ValueError("Choices require a fixed unaided attempt")
        if not self._rubric.choices:
            raise ValueError("No reviewed choices available")
        self._phase = "choices"
        return self._rubric.choices

    def choose(self, choice_id: str | None) -> None:
        if self._phase != "choices":
            raise ValueError("Choices are not awaiting a selection")
        if choice_id is None:
            self._choice = "abstained"
        elif choice_id not in {choice.choice_id for choice in self._rubric.choices}:
            raise ValueError("Unknown choice")
        elif choice_id == self._rubric.correct_choice_id:
            self._choice = "correct"
        else:
            self._choice = "incorrect"
        self._phase = "selected"

    def reveal(self) -> tuple[tuple[str, ...], Match | None, ChoiceOutcome]:
        if self._phase not in ("attempted", "selected"):
            raise ValueError("Feedback requires attempt and any pending choice decision")
        self._phase = "revealed"
        return self._rubric.accepted, self._match, self._choice

    def assess(self, rating: Rating) -> RetrievalEvidence:
        if self._phase != "revealed" or self._mode is None:
            raise ValueError("Assessment requires feedback")
        if rating not in ("again", "hard", "good", "easy"):
            raise ValueError("Invalid self-assessment")
        self._phase = "assessed"
        return RetrievalEvidence(
            EVIDENCE_VERSION,
            self._rubric.artifact_sha256,
            self._rubric.unit_id,
            self._rubric.sha256,
            self._mode,
            self._match,
            self._choice,
            rating,
        )
