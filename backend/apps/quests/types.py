"""Typed shapes for the quests API payloads and domain results.

These are typing-only (``typing.TypedDict``); they add no runtime behavior and
exist so the JSON-shaped values produced by the quests services and providers
carry precise key/value types instead of a bare ``dict``.
"""

from typing import Any, NotRequired, TypedDict


class OptionDict(TypedDict):
    order_index: int
    label: str
    value: str
    icon: str


class ChallengeDict(TypedDict):
    order_index: int
    subject: str
    topic: str
    input_type: str
    display_text: str
    spoken_text: str
    hint_text: str
    expected_answer: str
    accepted_aliases: list[str]
    recognition_mode: str
    points: int
    options: list[OptionDict]


class RecognitionResult(TypedDict):
    transcribed_text: str
    confidence: float


class AttemptResult(TypedDict):
    is_correct: bool
    points_awarded: int
    score: int
    transcribed_text: str | None
    correct_answer: str | None
    feedback: str
    auto_failed: NotRequired[bool]


class TopicStats(TypedDict):
    attempts: int
    correct: int
    retries: int
    skipped: int


class TopicRow(TypedDict):
    topic: str
    attempts: int
    correct: int
    retries: int
    skipped: int
    accuracy: float


class ChallengeAggregateRow(TypedDict):
    id: str
    display_text: str
    topic: str
    input_type: str
    attempts: int
    correct: int
    retries: int
    skipped: int


class ChallengeReportRow(TypedDict):
    id: str
    display_text: str
    topic: str
    input_type: str
    points: int
    attempts: int
    answers: list[str]
    correct: bool
    retries: int
    skipped: bool
    points_awarded: int


class PlaythroughReport(TypedDict):
    playthrough: dict[str, Any]
    attempts_count: int
    total_points: int
    points_earned: int
    topics: list[TopicRow]
    challenges: list[ChallengeReportRow]
