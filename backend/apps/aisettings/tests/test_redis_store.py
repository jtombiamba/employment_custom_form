import redis

from apps.aisettings.services.redis import RuntimeStore


class _BrokenRedis:
    def get(self, key):
        raise redis.exceptions.ConnectionError("down")

    def set(self, key, value):
        raise redis.exceptions.ConnectionError("down")

    def delete(self, key):
        raise redis.exceptions.ConnectionError("down")


def test_get_set_delete(kv):
    store = RuntimeStore(client=kv, prefix="ai:model")
    store.set("text:qwen", "qwen-flash")
    assert kv.data["ai:model:text:qwen"] == "qwen-flash"
    assert store.get("text:qwen") == "qwen-flash"
    store.delete("text:qwen")
    assert store.get("text:qwen") is None


def test_read_degrades_when_redis_down():
    store = RuntimeStore(client=_BrokenRedis(), prefix="ai:model")
    assert store.get("text:qwen") is None


def test_write_degrades_when_redis_down():
    store = RuntimeStore(client=_BrokenRedis(), prefix="ai:model")
    store.set("text:qwen", "qwen-flash")
    store.delete("text:qwen")
