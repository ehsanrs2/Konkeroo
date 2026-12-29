"""Versioned, terminal-independent contracts for the private learning client."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Literal

from english_exam import m4_events
from english_exam.m4_adaptive import Progress, build_adaptive_queue
from english_exam.m4_assessment import Choice, ChoiceOutcome, Match, Mode
from english_exam.m4_evidence import (
    EvidenceEventStore,
    RecordedEvidence,
    RecordedRetrievalSession,
    RetrievalFeedback,
)
from english_exam.m4_practice import Feedback, Rating

CONTRACT_VERSION = "learning-client-contract-v1"
SessionPhase = Literal[
    "ready",
    "presented",
    "attempted",
    "choices",
    "selected",
    "revealed",
    "submitted",
    "completed",
    "aborted",
]


class StaleRevisionError(ValueError):
    """The client request does not match the pinned content or rubric catalog."""


def _digest(value: str) -> None:
    if not isinstance(value, str) or len(value) != 64:
        raise ValueError("Invalid SHA-256")
    if any(char not in "0123456789abcdef" for char in value):
        raise ValueError("Invalid SHA-256")


def _version(value: str) -> None:
    if value != CONTRACT_VERSION:
        raise ValueError("Unsupported client contract version")


def _progress_dict(progress: ProgressContract) -> dict:
    return {
        "eligible": progress.eligible,
        "reviewed": progress.reviewed,
        "due": progress.due,
        "new": progress.new,
        "events": progress.events,
        "latest_again": progress.latest_again,
        "latest_hard": progress.latest_hard,
        "latest_good": progress.latest_good,
        "latest_easy": progress.latest_easy,
    }


@dataclass(frozen=True)
class RevisionContract:
    content_sha256: str
    catalog_sha256: str
    review_sha256: str
    audit_sha256: str

    def __post_init__(self) -> None:
        for value in (
            self.content_sha256,
            self.catalog_sha256,
            self.review_sha256,
            self.audit_sha256,
        ):
            _digest(value)

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "content_sha256": self.content_sha256,
            "catalog_sha256": self.catalog_sha256,
            "review_sha256": self.review_sha256,
            "audit_sha256": self.audit_sha256,
        }

    @classmethod
    def from_dict(cls, value: dict) -> RevisionContract:
        _version(value.get("version"))
        return cls(
            value["content_sha256"],
            value["catalog_sha256"],
            value["review_sha256"],
            value["audit_sha256"],
        )


@dataclass(frozen=True)
class SessionRequest:
    learner_id: str
    revision: RevisionContract
    due_limit: int = 20
    new_limit: int = 10
    diversify_activity_types: bool = True

    def __post_init__(self) -> None:
        m4_events._identifier(self.learner_id)
        for value in (self.due_limit, self.new_limit):
            if type(value) is not int or value < 0:
                raise ValueError("Expected nonnegative session limit")
        if type(self.diversify_activity_types) is not bool:
            raise ValueError("Expected boolean activity diversity")

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "learner_id": self.learner_id,
            "revision": self.revision.to_dict(),
            "due_limit": self.due_limit,
            "new_limit": self.new_limit,
            "diversify_activity_types": self.diversify_activity_types,
        }

    @classmethod
    def from_dict(cls, value: dict) -> SessionRequest:
        _version(value.get("version"))
        return cls(
            value["learner_id"],
            RevisionContract.from_dict(value["revision"]),
            value.get("due_limit", 20),
            value.get("new_limit", 10),
            value.get("diversify_activity_types", True),
        )


@dataclass(frozen=True)
class ItemContract:
    artifact_sha256: str
    unit_id: str
    category: Literal["review", "new"]

    def __post_init__(self) -> None:
        _digest(self.artifact_sha256)
        m4_events._identifier(self.unit_id)
        if self.category not in ("review", "new"):
            raise ValueError("Invalid item category")

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "artifact_sha256": self.artifact_sha256,
            "unit_id": self.unit_id,
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, value: dict) -> ItemContract:
        _version(value.get("version"))
        return cls(value["artifact_sha256"], value["unit_id"], value["category"])


@dataclass(frozen=True)
class ContentContract:
    artifact_sha256: str
    unit_id: str
    concept_id: str
    unit_type: str
    prompt: str
    choices_available: bool

    def __post_init__(self) -> None:
        _digest(self.artifact_sha256)
        for value in (self.unit_id, self.concept_id, self.unit_type):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid content identity")
        if not isinstance(self.prompt, str) or not self.prompt.strip():
            raise ValueError("Invalid prompt")
        if type(self.choices_available) is not bool:
            raise ValueError("Expected boolean choice availability")

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "artifact_sha256": self.artifact_sha256,
            "unit_id": self.unit_id,
            "concept_id": self.concept_id,
            "unit_type": self.unit_type,
            "prompt": self.prompt,
            "choices_available": self.choices_available,
        }

    @classmethod
    def from_dict(cls, value: dict) -> ContentContract:
        _version(value.get("version"))
        return cls(
            value["artifact_sha256"],
            value["unit_id"],
            value["concept_id"],
            value["unit_type"],
            value["prompt"],
            value["choices_available"],
        )


@dataclass(frozen=True)
class ChoiceContract:
    choice_id: str
    text: str

    def __post_init__(self) -> None:
        if not isinstance(self.choice_id, str) or not self.choice_id.strip():
            raise ValueError("Invalid choice identity")
        if not isinstance(self.text, str) or not self.text.strip():
            raise ValueError("Invalid choice text")

    def to_dict(self) -> dict:
        return {"version": CONTRACT_VERSION, "choice_id": self.choice_id, "text": self.text}

    @classmethod
    def from_choice(cls, choice: Choice) -> ChoiceContract:
        return cls(choice.choice_id, choice.text)

    @classmethod
    def from_dict(cls, value: dict) -> ChoiceContract:
        _version(value.get("version"))
        return cls(value["choice_id"], value["text"])


@dataclass(frozen=True)
class FeedbackContract:
    expected_answer: str
    explanation: str
    grading_guidance: str
    caveats: tuple[str, ...]
    accepted_answers: tuple[str, ...]
    typed_match: Match | None
    choice_outcome: ChoiceOutcome

    def __post_init__(self) -> None:
        for value in (self.expected_answer, self.explanation, self.grading_guidance):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid feedback text")
        if not isinstance(self.caveats, tuple) or not all(
            isinstance(item, str) and item.strip() for item in self.caveats
        ):
            raise ValueError("Invalid feedback caveats")
        if not isinstance(self.accepted_answers, tuple) or not all(
            isinstance(item, str) and item.strip() for item in self.accepted_answers
        ):
            raise ValueError("Invalid accepted answers")
        if self.typed_match not in (None, "matched", "known_incorrect", "unknown"):
            raise ValueError("Invalid typed match")
        if self.choice_outcome not in ("not_shown", "correct", "incorrect", "abstained"):
            raise ValueError("Invalid choice outcome")

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "expected_answer": self.expected_answer,
            "explanation": self.explanation,
            "grading_guidance": self.grading_guidance,
            "caveats": list(self.caveats),
            "accepted_answers": list(self.accepted_answers),
            "typed_match": self.typed_match,
            "choice_outcome": self.choice_outcome,
        }

    @classmethod
    def from_dict(cls, value: dict) -> FeedbackContract:
        _version(value.get("version"))
        return cls(
            value["expected_answer"],
            value["explanation"],
            value["grading_guidance"],
            tuple(value["caveats"]),
            tuple(value["accepted_answers"]),
            value["typed_match"],
            value["choice_outcome"],
        )


@dataclass(frozen=True)
class AssessmentContract:
    event_id: str
    artifact_sha256: str
    unit_id: str
    attempt_mode: Mode
    typed_match: Match | None
    choice_outcome: ChoiceOutcome
    rating: Rating
    occurred_at: int

    def __post_init__(self) -> None:
        m4_events._identifier(self.event_id)
        _digest(self.artifact_sha256)
        m4_events._identifier(self.unit_id)
        if self.attempt_mode not in ("mental", "typed", "abstained"):
            raise ValueError("Invalid attempt mode")
        if self.typed_match not in (None, "matched", "known_incorrect", "unknown"):
            raise ValueError("Invalid typed match")
        if (self.attempt_mode == "typed") != (self.typed_match is not None):
            raise ValueError("Typed match must match attempt mode")
        if self.choice_outcome not in ("not_shown", "correct", "incorrect", "abstained"):
            raise ValueError("Invalid choice outcome")
        if self.rating not in ("again", "hard", "good", "easy"):
            raise ValueError("Invalid rating")
        m4_events._timestamp(self.occurred_at)

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "event_id": self.event_id,
            "artifact_sha256": self.artifact_sha256,
            "unit_id": self.unit_id,
            "attempt_mode": self.attempt_mode,
            "typed_match": self.typed_match,
            "choice_outcome": self.choice_outcome,
            "rating": self.rating,
            "occurred_at": self.occurred_at,
        }

    @classmethod
    def from_dict(cls, value: dict) -> AssessmentContract:
        _version(value.get("version"))
        return cls(
            value["event_id"],
            value["artifact_sha256"],
            value["unit_id"],
            value["attempt_mode"],
            value["typed_match"],
            value["choice_outcome"],
            value["rating"],
            value["occurred_at"],
        )


@dataclass(frozen=True)
class ProgressContract:
    eligible: int
    reviewed: int
    due: int
    new: int
    events: int
    latest_again: int
    latest_hard: int
    latest_good: int
    latest_easy: int

    @classmethod
    def from_progress(cls, progress: Progress) -> ProgressContract:
        return cls(
            progress.eligible,
            progress.reviewed,
            progress.due,
            progress.new,
            progress.events,
            progress.latest_again,
            progress.latest_hard,
            progress.latest_good,
            progress.latest_easy,
        )

    def __post_init__(self) -> None:
        if any(type(value) is not int or value < 0 for value in self.__dict__.values()):
            raise ValueError("Invalid progress counters")

    def to_dict(self) -> dict:
        return {"version": CONTRACT_VERSION, **_progress_dict(self)}

    @classmethod
    def from_dict(cls, value: dict) -> ProgressContract:
        _version(value.get("version"))
        return cls(**{key: value[key] for key in _progress_dict(cls(0, 0, 0, 0, 0, 0, 0, 0, 0))})


@dataclass(frozen=True)
class CatalogUnitContract:
    artifact_sha256: str
    unit_id: str
    cluster_id: str
    kind: str
    source_count: int
    unit_type: str
    prompt_sha256: str
    rubric_available: bool
    choices_available: bool

    def __post_init__(self) -> None:
        _digest(self.artifact_sha256)
        _digest(self.prompt_sha256)
        for value in (self.unit_id, self.cluster_id, self.unit_type):
            if not isinstance(value, str) or not value.strip():
                raise ValueError("Invalid catalog unit identity")
        m4_events._identifier(self.unit_id)
        m4_events._identifier(self.cluster_id)
        if self.kind not in ("vocabulary", "collocation", "grammar", "skill", "semantic_relation"):
            raise ValueError("Invalid catalog concept kind")
        if type(self.source_count) is not int or self.source_count < 0:
            raise ValueError("Invalid source count")
        if type(self.rubric_available) is not bool or type(self.choices_available) is not bool:
            raise ValueError("Expected boolean catalog availability")
        if self.choices_available and not self.rubric_available:
            raise ValueError("Choices require a rubric")

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "artifact_sha256": self.artifact_sha256,
            "unit_id": self.unit_id,
            "cluster_id": self.cluster_id,
            "kind": self.kind,
            "source_count": self.source_count,
            "unit_type": self.unit_type,
            "prompt_sha256": self.prompt_sha256,
            "rubric_available": self.rubric_available,
            "choices_available": self.choices_available,
        }

    @classmethod
    def from_unit(
        cls,
        unit: m4_events.UnitMetadata,
        *,
        rubric_available: bool,
        choices_available: bool,
    ) -> CatalogUnitContract:
        return cls(
            unit.artifact_sha256,
            unit.unit_id,
            unit.cluster_id,
            unit.kind,
            unit.source_count,
            unit.unit_type,
            unit.prompt_sha256,
            rubric_available,
            choices_available,
        )

    @classmethod
    def from_dict(cls, value: dict) -> CatalogUnitContract:
        _version(value.get("version"))
        return cls(
            value["artifact_sha256"],
            value["unit_id"],
            value["cluster_id"],
            value["kind"],
            value["source_count"],
            value["unit_type"],
            value["prompt_sha256"],
            value["rubric_available"],
            value["choices_available"],
        )


@dataclass(frozen=True)
class CatalogContract:
    revision: RevisionContract
    activity_types: tuple[str, ...]
    units: tuple[CatalogUnitContract, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.activity_types, tuple) or any(
            not isinstance(item, str) or not item.strip() for item in self.activity_types
        ):
            raise ValueError("Invalid catalog activity types")
        if len(set(self.activity_types)) != len(self.activity_types):
            raise ValueError("Duplicate catalog activity type")
        if not isinstance(self.units, tuple) or not all(
            isinstance(item, CatalogUnitContract) for item in self.units
        ):
            raise ValueError("Invalid catalog units")
        keys = {(item.artifact_sha256, item.unit_id) for item in self.units}
        if len(keys) != len(self.units):
            raise ValueError("Duplicate catalog unit")
        if set(self.activity_types) != {item.unit_type for item in self.units}:
            raise ValueError("Catalog activity types mismatch")

    def find(self, artifact_sha256: str, unit_id: str) -> CatalogUnitContract | None:
        return next(
            (
                item
                for item in self.units
                if (item.artifact_sha256, item.unit_id) == (artifact_sha256, unit_id)
            ),
            None,
        )

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "revision": self.revision.to_dict(),
            "activity_types": list(self.activity_types),
            "units": [item.to_dict() for item in self.units],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_dict(cls, value: dict) -> CatalogContract:
        _version(value.get("version"))
        return cls(
            RevisionContract.from_dict(value["revision"]),
            tuple(value["activity_types"]),
            tuple(CatalogUnitContract.from_dict(item) for item in value["units"]),
        )


class CatalogAdapter:
    """Read-only, terminal-independent view of the pinned eligible catalog.

    The adapter exposes unit identities, activity types and rubric/choice
    availability without revealing prompts or answers. Opening content still
    goes through ClientSession and the existing pinned store lifecycle.
    """

    def __init__(self, store: EvidenceEventStore, revision: RevisionContract):
        self._store = store
        self._revision = revision
        self._units = _check_revision(store, revision)

    @property
    def revision(self) -> RevisionContract:
        return self._revision

    def contract(self) -> CatalogContract:
        units = tuple(
            CatalogUnitContract.from_unit(
                unit,
                rubric_available=self._store.has_rubric(*unit.key),
                choices_available=self._store.has_choices(*unit.key),
            )
            for unit in self._units
        )
        activity_types = tuple(sorted({unit.unit_type for unit in self._units}))
        return CatalogContract(self._revision, activity_types, units)

    def request(
        self,
        learner_id: str,
        *,
        due_limit: int = 20,
        new_limit: int = 10,
        diversify_activity_types: bool = True,
    ) -> SessionRequest:
        return SessionRequest(
            learner_id,
            self._revision,
            due_limit,
            new_limit,
            diversify_activity_types,
        )

    def start_session(self, request: SessionRequest, session_id: str, now: int) -> ClientSession:
        if request.revision != self._revision:
            raise StaleRevisionError("Session revision mismatch")
        return ClientSession.start(self._store, request, session_id, now)

    def resume_session(
        self,
        request: SessionRequest,
        state: SessionContract | dict,
        now: int,
    ) -> ClientSession:
        if request.revision != self._revision:
            raise StaleRevisionError("Session revision mismatch")
        return ClientSession.resume(self._store, request, state, now)


@dataclass(frozen=True)
class SessionContract:
    session_id: str
    learner_id: str
    revision: RevisionContract
    phase: SessionPhase
    planned: tuple[ItemContract, ...]
    index: int
    current: ContentContract | None
    active_event_id: str | None
    progress: ProgressContract
    last_submission: AssessmentContract | None
    feedback: FeedbackContract | None = None

    def __post_init__(self) -> None:
        m4_events._identifier(self.session_id)
        m4_events._identifier(self.learner_id)
        if self.phase not in (
            "ready",
            "presented",
            "attempted",
            "choices",
            "selected",
            "revealed",
            "submitted",
            "completed",
            "aborted",
        ):
            raise ValueError("Invalid session phase")
        if not isinstance(self.planned, tuple) or not all(
            isinstance(item, ItemContract) for item in self.planned
        ):
            raise ValueError("Invalid planned items")
        if type(self.index) is not int or not 0 <= self.index <= len(self.planned):
            raise ValueError("Invalid session index")
        if self.active_event_id is not None:
            m4_events._identifier(self.active_event_id)
        if (
            self.phase
            in (
                "presented",
                "attempted",
                "choices",
                "selected",
                "revealed",
            )
            and self.current is None
        ):
            raise ValueError("Active session requires current content")
        if self.phase == "submitted" and self.last_submission is None:
            raise ValueError("Submitted session requires assessment")
        if self.phase == "revealed" and self.feedback is None:
            raise ValueError("Revealed session requires feedback")

    def to_dict(self) -> dict:
        return {
            "version": CONTRACT_VERSION,
            "session_id": self.session_id,
            "learner_id": self.learner_id,
            "revision": self.revision.to_dict(),
            "phase": self.phase,
            "planned": [item.to_dict() for item in self.planned],
            "index": self.index,
            "current": None if self.current is None else self.current.to_dict(),
            "active_event_id": self.active_event_id,
            "progress": self.progress.to_dict(),
            "last_submission": None
            if self.last_submission is None
            else self.last_submission.to_dict(),
            "feedback": None if self.feedback is None else self.feedback.to_dict(),
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, sort_keys=True)

    @classmethod
    def from_dict(cls, value: dict) -> SessionContract:
        _version(value.get("version"))
        return cls(
            value["session_id"],
            value["learner_id"],
            RevisionContract.from_dict(value["revision"]),
            value["phase"],
            tuple(ItemContract.from_dict(item) for item in value["planned"]),
            value["index"],
            None if value["current"] is None else ContentContract.from_dict(value["current"]),
            value["active_event_id"],
            ProgressContract.from_dict(value["progress"]),
            None
            if value["last_submission"] is None
            else AssessmentContract.from_dict(value["last_submission"]),
            None
            if value.get("feedback") is None
            else FeedbackContract.from_dict(value["feedback"]),
        )


def _check_revision(
    store: EvidenceEventStore, revision: RevisionContract
) -> tuple[m4_events.UnitMetadata, ...]:
    if store.snapshot_sha256 != revision.content_sha256:
        raise StaleRevisionError("Content snapshot revision mismatch")
    if store.catalog_sha256 != revision.catalog_sha256:
        raise StaleRevisionError("Rubric catalog revision mismatch")
    try:
        return store.adaptive_catalog(revision.review_sha256, revision.audit_sha256)
    except ValueError as exc:
        raise StaleRevisionError("Curriculum mapping revision mismatch") from exc


class ClientSession:
    """A serializable application session over the existing private event store.

    The class contains no terminal I/O. Raw typed responses are held only in the
    in-memory assessment state and are never included in a client contract.
    """

    def __init__(
        self,
        store: EvidenceEventStore,
        request: SessionRequest,
        session_id: str,
        now: int,
        *,
        planned: tuple[ItemContract, ...] | None = None,
        index: int = 0,
    ):
        m4_events._identifier(session_id)
        _check_revision(store, request.revision)
        if type(now) is not int or now < 0:
            raise ValueError("Expected nonnegative UTC epoch seconds")
        self._store = store
        self._request = request
        self._session_id = session_id
        self._now = now
        if planned is None:
            queue = build_adaptive_queue(
                store,
                request.learner_id,
                now,
                review_sha256=request.revision.review_sha256,
                audit_sha256=request.revision.audit_sha256,
                due_limit=request.due_limit,
                new_limit=request.new_limit,
                diversify_unit_types=request.diversify_activity_types,
            )
            planned = tuple(
                ItemContract(item.artifact_sha256, item.unit_id, "review") for item in queue.due
            ) + tuple(ItemContract(item.artifact_sha256, item.unit_id, "new") for item in queue.new)
        if type(index) is not int or not 0 <= index <= len(planned):
            raise ValueError("Invalid session index")
        self._planned = planned
        self._index = index
        self._phase: SessionPhase = "ready" if index < len(planned) else "completed"
        self._current: ContentContract | None = None
        self._active_event_id: str | None = None
        self._active: RecordedRetrievalSession | object | None = None
        self._retrieval = False
        self._feedback: FeedbackContract | None = None
        self._last_submission: AssessmentContract | None = None
        self._attempt_mode: Mode | None = None

    @classmethod
    def start(
        cls, store: EvidenceEventStore, request: SessionRequest, session_id: str, now: int
    ) -> ClientSession:
        return cls(store, request, session_id, now)

    @classmethod
    def resume(
        cls,
        store: EvidenceEventStore,
        request: SessionRequest,
        state: SessionContract | dict,
        now: int,
    ) -> ClientSession:
        contract = SessionContract.from_dict(state) if isinstance(state, dict) else state
        if contract.learner_id != request.learner_id:
            raise ValueError("Session learner mismatch")
        if contract.revision != request.revision:
            raise StaleRevisionError("Session revision mismatch")
        session = cls(
            store,
            request,
            contract.session_id,
            now,
            planned=contract.planned,
            index=contract.index,
        )
        session._last_submission = contract.last_submission
        if contract.phase == "submitted":
            session._phase = "submitted"
            session._active_event_id = contract.active_event_id
        elif contract.phase in (
            "presented",
            "attempted",
            "choices",
            "selected",
            "revealed",
        ):
            # An unsubmitted in-memory attempt is intentionally discarded. The
            # same item can be reopened; no raw response crosses a restart.
            session._phase = "ready"
            session._active_event_id = contract.active_event_id
        elif contract.phase in ("aborted", "completed"):
            session._phase = contract.phase
        return session

    @property
    def phase(self) -> SessionPhase:
        return self._phase

    def _progress(self) -> ProgressContract:
        queue = build_adaptive_queue(
            self._store,
            self._request.learner_id,
            self._now,
            review_sha256=self._request.revision.review_sha256,
            audit_sha256=self._request.revision.audit_sha256,
            due_limit=0,
            new_limit=0,
            diversify_unit_types=False,
        )
        return ProgressContract.from_progress(queue.progress)

    def contract(self) -> SessionContract:
        return SessionContract(
            self._session_id,
            self._request.learner_id,
            self._request.revision,
            self._phase,
            self._planned,
            self._index,
            self._current,
            self._active_event_id,
            self._progress(),
            self._last_submission,
            self._feedback,
        )

    def open_item(self, event_id: str) -> ContentContract | None:
        if self._phase == "submitted":
            self._index += 1
            self._current = None
            self._active = None
            self._feedback = None
            self._active_event_id = None
            self._attempt_mode = None
            self._last_submission = None
            self._phase = "completed" if self._index == len(self._planned) else "ready"
        if self._phase == "completed":
            return None
        if self._phase == "aborted":
            raise ValueError("Session is aborted")
        if self._phase != "ready":
            if event_id != self._active_event_id:
                raise ValueError("An item is already open")
            return self._current
        m4_events._identifier(event_id)
        item = self._planned[self._index]
        if self._active_event_id is not None and event_id != self._active_event_id:
            raise ValueError("Restart must reuse the active event ID")
        self._active_event_id = event_id
        if self._store.has_rubric(item.artifact_sha256, item.unit_id):
            self._active = self._store.begin_retrieval(
                self._request.learner_id, event_id, item.artifact_sha256, item.unit_id
            )
            self._retrieval = True
            choices_available = self._store.has_choices(item.artifact_sha256, item.unit_id)
        else:
            self._active = self._store.begin(
                self._request.learner_id, event_id, item.artifact_sha256, item.unit_id
            )
            self._retrieval = False
            choices_available = False
        prompt = self._active.prompt  # type: ignore[union-attr]
        self._current = ContentContract(
            item.artifact_sha256,
            item.unit_id,
            prompt.concept_id,
            prompt.unit_type,
            prompt.text,
            choices_available,
        )
        self._phase = "presented"
        return self._current

    def attempt(self, mode: Mode, response: str | None = None) -> None:
        if self._phase != "presented" or self._active is None:
            raise ValueError("Attempt requires an open item")
        if self._retrieval:
            self._active.attempt(mode, response)  # type: ignore[union-attr]
        else:
            if mode not in ("mental", "abstained") or response is not None:
                raise ValueError("Legacy items require mental or abstained attempts")
            self._active.record_attempt()  # type: ignore[union-attr]
        self._attempt_mode = mode
        self._phase = "attempted"

    def choices(self) -> tuple[ChoiceContract, ...]:
        if not self._retrieval or self._active is None:
            raise ValueError("No reviewed choices available")
        if self._phase != "attempted":
            raise ValueError("Choices require a fixed unaided attempt")
        choices = self._active.show_choices()  # type: ignore[union-attr]
        self._phase = "choices"
        return tuple(ChoiceContract.from_choice(choice) for choice in choices)

    def choose(self, choice_id: str | None) -> None:
        if not self._retrieval or self._active is None or self._phase != "choices":
            raise ValueError("Choices are not awaiting a selection")
        self._active.choose(choice_id)  # type: ignore[union-attr]
        self._phase = "selected"

    def reveal(self) -> FeedbackContract:
        if self._active is None or self._phase not in ("attempted", "choices", "selected"):
            raise ValueError("Feedback requires an attempt")
        if self._retrieval:
            result: RetrievalFeedback = self._active.reveal()  # type: ignore[union-attr]
            feedback = result.feedback
            contract = FeedbackContract(
                feedback.expected_answer,
                feedback.explanation,
                feedback.grading_guidance,
                feedback.caveats,
                result.accepted,
                result.typed_match,
                result.choice_outcome,
            )
        else:
            feedback: Feedback = self._active.reveal()  # type: ignore[union-attr]
            contract = FeedbackContract(
                feedback.expected_answer,
                feedback.explanation,
                feedback.grading_guidance,
                feedback.caveats,
                (),
                None,
                "not_shown",
            )
        self._feedback = contract
        self._phase = "revealed"
        return contract

    def submit(self, rating: Rating, occurred_at: int) -> AssessmentContract:
        if self._phase == "submitted" and self._last_submission is not None:
            if (rating, occurred_at) != (
                self._last_submission.rating,
                self._last_submission.occurred_at,
            ):
                raise ValueError("Submission already fixed")
            return self._last_submission
        if self._phase != "revealed" or self._active is None or self._attempt_mode is None:
            raise ValueError("Submission requires revealed feedback")
        self._now = max(self._now, occurred_at)
        result = self._active.complete(rating, occurred_at)  # type: ignore[union-attr]
        if isinstance(result, RecordedEvidence):
            event = result.event
            evidence = result.evidence
            assessment = AssessmentContract(
                event.event_id,
                event.artifact_sha256,
                event.unit_id,
                evidence.attempt_mode,
                evidence.typed_match,
                evidence.choice_outcome,
                event.rating,
                event.occurred_at,
            )
        else:
            assessment = AssessmentContract(
                result.event_id,
                result.artifact_sha256,
                result.unit_id,
                self._attempt_mode,
                None,
                "not_shown",
                result.rating,
                result.occurred_at,
            )
        self._last_submission = assessment
        self._phase = "submitted"
        return assessment

    def abort(self) -> SessionContract:
        if self._phase not in ("submitted", "completed"):
            self._phase = "aborted"
            self._active = None
            self._current = None
            self._feedback = None
        return self.contract()
