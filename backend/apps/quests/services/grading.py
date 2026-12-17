"""Answer grading logic."""

import re
from typing import Any

from apps.quests.models import Challenge


def normalize(answer: Any) -> str:
    """Normalize an answer for comparison: strip, lowercase, collapse spaces."""
    return re.sub(r"\s+", " ", str(answer).strip().lower())


def normalize_numeric(answer: Any) -> str:
    """Normalize a numeric answer, stripping thousands separators and spaces."""
    text = str(answer).replace(" ", "").replace("\u00a0", "")
    if text in {"", "-"}:
        return text
    return text


def grade_answer(challenge: Challenge, answer: str) -> bool:
    """Return True if ``answer`` matches the challenge's expected answer.

    Supports exact match, accepted aliases, and numeric normalization.
    """
    expected = challenge.expected_answer
    answer = normalize(answer)
    expected_norm = normalize(expected)

    if expected_norm and answer == expected_norm:
        return True

    aliases = [normalize(a) for a in (challenge.accepted_aliases or [])]
    if answer in aliases:
        return True

    # Numeric normalization for math answers (e.g. "8" == "08" == "8,0")
    if challenge.recognition_mode == "numeric_digit":
        numeric_answer = normalize_numeric(answer)
        numeric_expected = normalize_numeric(expected)
        if numeric_expected and numeric_answer:
            try:
                if float(numeric_answer.replace(",", ".")) == float(
                    numeric_expected.replace(",", ".")
                ):
                    return True
            except ValueError:
                pass

    return False
