"""Registry mapping job names to callable handlers.

Handlers are registered via :func:`register` from the apps that own the work
(e.g. ``apps.quests.tasks``, ``apps.responses.tasks``).
"""

from collections.abc import Callable
from typing import Any, TypeVar

T = TypeVar("T", bound=Callable[..., Any])

_registry: dict[str, Callable[..., Any]] = {}


def register(name: str) -> Callable[[T], T]:
    """Return a decorator that registers the wrapped function under ``name``."""

    def decorator(func: T) -> T:
        _registry[name] = func
        return func

    return decorator


def get_handler(name: str) -> Callable[..., Any]:
    try:
        return _registry[name]
    except KeyError:
        raise LookupError(f"No job handler registered for {name!r}") from None


def get_handler_optional(name: str) -> Callable[..., Any] | None:
    """Return the handler registered for ``name``, or ``None`` when absent."""
    return _registry.get(name)
