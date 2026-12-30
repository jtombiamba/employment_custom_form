import pytest

from apps.aisettings.services.resolver import clear_model_cache


class FakeKV:
    """In-memory stand-in for both a Redis client and a RuntimeStore."""

    def __init__(self, data=None):
        self.data = dict(data or {})

    def get(self, name):
        return self.data.get(name)

    def set(self, name, value):
        self.data[name] = value

    def delete(self, name):
        self.data.pop(name, None)


@pytest.fixture
def kv():
    return FakeKV()


@pytest.fixture
def store(kv):
    return kv


@pytest.fixture(autouse=True)
def _clear_model_cache():
    clear_model_cache()
    yield
    clear_model_cache()
