"""Event-driven Prometheus metric definitions and record helpers.

Services and views import the small ``record_*`` helpers here instead of
touching ``prometheus_client`` directly, keeping the metrics surface in one
place and the call sites terse.
"""

from prometheus_client import Counter, Gauge, Histogram

QUESTS_CREATED = Counter(
    "kids_quests_created_total",
    "Total number of quests created.",
)
QUEST_VERSIONS_CREATED = Counter(
    "kids_quest_versions_created_total",
    "Total number of quest versions created.",
)
CHALLENGES_CREATED = Counter(
    "kids_challenges_created_total",
    "Total number of challenges created.",
    ["input_type"],
)
DICTATIONS_CREATED = Counter(
    "kids_dictations_created_total",
    "Total number of dictation challenges created.",
)
TOPUPS_CREATED = Counter(
    "kids_topups_created_total",
    "Total number of credit top-ups created.",
)
CHALLENGES_PER_QUEST = Histogram(
    "kids_challenges_per_quest_version",
    "Number of challenges in a published quest version.",
    buckets=[1, 2, 3, 5, 8, 10, 15, 20],
)
PLAYTHROUGHS_CREATED = Counter(
    "kids_playthroughs_created_total",
    "Total number of playthroughs started.",
)
ATTEMPTS_TOTAL = Counter(
    "kids_attempts_total",
    "Total number of answer attempts by outcome.",
    ["outcome"],
)
AI_CALL_DURATION = Histogram(
    "kids_ai_call_duration_seconds",
    "Duration of AI provider calls in seconds.",
    ["capability", "provider"],
    buckets=[0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0, 30.0],
)
CIRCUIT_BREAKER_STATE = Gauge(
    "kids_circuit_breaker_state",
    "Circuit breaker state: 0=closed, 1=open, 2=half-open.",
    ["capability", "provider"],
    multiprocess_mode="max",
)


def record_quest_created() -> None:
    QUESTS_CREATED.inc()


def record_quest_version_created() -> None:
    QUEST_VERSIONS_CREATED.inc()


def record_challenge_created(input_type: str) -> None:
    CHALLENGES_CREATED.labels(input_type=input_type).inc()
    if input_type == "dictee":
        DICTATIONS_CREATED.inc()


def record_topup_created() -> None:
    TOPUPS_CREATED.inc()


def record_challenges_per_quest(count: int) -> None:
    CHALLENGES_PER_QUEST.observe(count)


def record_playthrough_created() -> None:
    PLAYTHROUGHS_CREATED.inc()


def record_attempt(outcome: str) -> None:
    ATTEMPTS_TOTAL.labels(outcome=outcome).inc()


def record_ai_call_duration(capability: str, provider: str, seconds: float) -> None:
    AI_CALL_DURATION.labels(capability=capability, provider=provider).observe(seconds)


def set_circuit_breaker_state(capability: str, provider: str, state: int) -> None:
    CIRCUIT_BREAKER_STATE.labels(capability=capability, provider=provider).set(state)
