"""Redis access for runtime model overrides.

Redis is a best-effort mirror of the Postgres rows: reads return ``None`` and
writes are dropped when Redis is unavailable, so a Redis outage can never break
the AI call path. The Postgres row remains the source of truth.
"""

import logging

import redis
from django.conf import settings

logger = logging.getLogger(__name__)

_client = None


def _redis_client():
    """Return a lazily-created, process-wide Redis client (decode bytes to str)."""
    global _client
    if _client is None:
        _client = redis.from_url(
            settings.RUNTIME_CONFIG_REDIS_URL, decode_responses=True
        )
    return _client


class RuntimeStore:
    """Read/write the mirrored model overrides in Redis.

    ``client`` may be injected for tests; when omitted a shared client for
    ``RUNTIME_CONFIG_REDIS_URL`` is used.
    """

    def __init__(self, client=None, *, prefix=None):
        self._client = client
        self._prefix = (
            prefix if prefix is not None else settings.RUNTIME_CONFIG_REDIS_PREFIX
        )

    def key(self, name: str) -> str:
        return f"{self._prefix}:{name}"

    def get(self, name: str) -> str | None:
        try:
            return self._redis().get(self.key(name))
        except redis.exceptions.RedisError as exc:
            logger.warning("Runtime config Redis read failed key=%s: %s", name, exc)
            return None

    def set(self, name: str, value: str) -> None:
        try:
            self._redis().set(self.key(name), value)
        except redis.exceptions.RedisError as exc:
            logger.warning("Runtime config Redis write failed key=%s: %s", name, exc)

    def delete(self, name: str) -> None:
        try:
            self._redis().delete(self.key(name))
        except redis.exceptions.RedisError as exc:
            logger.warning("Runtime config Redis delete failed key=%s: %s", name, exc)

    def _redis(self):
        return self._client if self._client is not None else _redis_client()


_store = None


def get_runtime_store() -> RuntimeStore:
    """Return a shared :class:`RuntimeStore` for the default Redis client."""
    global _store
    if _store is None:
        _store = RuntimeStore()
    return _store
