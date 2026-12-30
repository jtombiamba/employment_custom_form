"""Deterministic report builders (no AI, no external calls).

These functions turn stored :class:`~apps.quests.models.Attempt` records into
the parent-facing report shapes: global aggregations for the quest overview and
a personalized, per-recipient breakdown for a single playthrough.
"""

from apps.quests.models import Attempt, Challenge, Playthrough
from apps.quests.types import (
    ChallengeAggregateRow,
    ChallengeReportRow,
    PlaythroughReport,
    TopicRow,
    TopicStats,
)


def _empty_topic_stats() -> TopicStats:
    return {"attempts": 0, "correct": 0, "retries": 0, "skipped": 0}


def _topic_accuracy(stats: TopicStats) -> float:
    answered = stats["attempts"] - stats["skipped"]
    return round(stats["correct"] / answered, 2) if answered else 0


def aggregate_topics(attempts: list[Attempt]) -> dict[str, TopicStats]:
    """Return ``{topic: {attempts, correct, retries, skipped}}`` for attempts."""
    topic_stats: dict[str, TopicStats] = {}
    for attempt in attempts:
        topic = attempt.challenge.topic or "sans thème"
        stats = topic_stats.setdefault(topic, _empty_topic_stats())
        stats["attempts"] += 1
        if attempt.skipped:
            stats["skipped"] += 1
        elif attempt.is_correct:
            stats["correct"] += 1
        else:
            stats["retries"] += 1
    return topic_stats


def serialize_topics(topic_stats: dict[str, TopicStats]) -> list[TopicRow]:
    """Flatten topic stats into the API's ``topics`` list with accuracy."""
    return [
        {
            "topic": topic,
            "attempts": stats["attempts"],
            "correct": stats["correct"],
            "retries": stats["retries"],
            "skipped": stats["skipped"],
            "accuracy": _topic_accuracy(stats),
        }
        for topic, stats in topic_stats.items()
    ]


def aggregate_challenges(
    challenges: list[Challenge], attempts: list[Attempt]
) -> list[ChallengeAggregateRow]:
    """Aggregate attempts per challenge across all recipients (quest overview)."""
    attempts_by_challenge: dict = {}
    for attempt in attempts:
        attempts_by_challenge.setdefault(attempt.challenge_id, []).append(attempt)

    rows = []
    for challenge in challenges:
        challenge_attempts = attempts_by_challenge.get(challenge.id, [])
        correct = sum(1 for a in challenge_attempts if a.is_correct)
        skipped = sum(1 for a in challenge_attempts if a.skipped)
        rows.append(
            {
                "id": str(challenge.id),
                "display_text": challenge.display_text,
                "topic": challenge.topic,
                "input_type": challenge.input_type,
                "attempts": len(challenge_attempts),
                "correct": correct,
                "retries": len(challenge_attempts) - correct - skipped,
                "skipped": skipped,
            }
        )
    return rows


def build_playthrough_report(
    playthrough: Playthrough,
    challenges: list[Challenge],
    attempts: list[Attempt],
) -> PlaythroughReport:
    """Build a personalized, per-recipient breakdown for one playthrough.

    ``attempts`` are assumed to belong to ``playthrough`` and be ordered
    chronologically; ``challenges`` are the challenges of the playthrough's
    quest version.
    """
    attempts_by_challenge: dict = {}
    for attempt in attempts:
        attempts_by_challenge.setdefault(attempt.challenge_id, []).append(attempt)

    challenge_rows: list[ChallengeReportRow] = []
    for challenge in challenges:
        challenge_attempts = attempts_by_challenge.get(challenge.id, [])
        challenge_rows.append(
            {
                "id": str(challenge.id),
                "display_text": challenge.display_text,
                "topic": challenge.topic,
                "input_type": challenge.input_type,
                "points": challenge.points,
                "attempts": len(challenge_attempts),
                "answers": [
                    a.answered_value for a in challenge_attempts if not a.skipped
                ],
                "correct": any(a.is_correct for a in challenge_attempts),
                "retries": sum(
                    1 for a in challenge_attempts if not a.is_correct and not a.skipped
                ),
                "skipped": any(a.skipped for a in challenge_attempts),
                "points_awarded": sum(a.points_awarded for a in challenge_attempts),
            }
        )

    return {
        "playthrough": {
            "id": str(playthrough.id),
            "child_name": playthrough.child_name,
            "status": playthrough.status,
            "score": playthrough.score,
            "created_at": playthrough.created_at,
            "completed_at": playthrough.completed_at,
        },
        "attempts_count": len(attempts),
        "total_points": sum(c.points for c in challenges),
        "points_earned": playthrough.score,
        "topics": serialize_topics(aggregate_topics(attempts)),
        "challenges": challenge_rows,
    }
