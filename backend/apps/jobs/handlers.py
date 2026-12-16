"""Registry mapping job names to callable handlers.

Handlers are registered via :func:`register` from the apps that own the work
(e.g. ``apps.quests.tasks``, ``apps.responses.tasks``).
"""

_registry = {}


def register(name):
    """Return a decorator that registers the wrapped function under ``name``."""

    def decorator(func):
        _registry[name] = func
        return func

    return decorator


def get_handler(name):
    try:
        return _registry[name]
    except KeyError:
        raise LookupError(f"No job handler registered for {name!r}") from None
