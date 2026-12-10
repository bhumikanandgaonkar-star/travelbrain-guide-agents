"""Tests for Redis cache fallback and hit/miss behavior in src/clients/cache.py."""

import asyncio
from unittest.mock import patch

import redis

from src.clients import cache


class FakeRedis:
    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def setex(self, key, ttl, payload):
        self.store[key] = payload


def test_build_key_deterministic():
    k1 = cache.build_key("dest", ("Goa",), {"a": 1, "b": 2})
    k2 = cache.build_key("dest", ("Goa",), {"b": 2, "a": 1})
    k3 = cache.build_key("dest", ("Paris",), {"a": 1, "b": 2})
    assert k1 == k2
    assert k1 != k3


def test_cache_status_disabled():
    with patch.object(cache, "CACHE_ENABLED", False), \
         patch.object(cache, "REDIS_URL", None):
        st = cache.status()
    assert st["enabled"] is False
    assert st["connected"] is False


def test_cached_sync_falls_back_when_redis_unavailable():
    calls = 0

    @cache.cached(prefix="test", ttl=60)
    def compute(x):
        nonlocal calls
        calls += 1
        return {"val": x * 2}

    with patch.object(cache, "get_client", return_value=None):
        assert compute(5) == {"val": 10}
        assert compute(5) == {"val": 10}
    assert calls == 2


def test_cached_sync_hit_and_miss_with_fake_redis():
    fake = FakeRedis()
    calls = 0

    @cache.cached(prefix="test", ttl=60)
    def compute(x):
        nonlocal calls
        calls += 1
        return {"val": x + 1}

    with patch.object(cache, "get_client", return_value=fake):
        assert compute(3) == {"val": 4}
        assert compute(3) == {"val": 4}
    assert calls == 1


def test_async_cached_fallback_and_hit():
    fake = FakeRedis()
    calls = 0

    @cache.async_cached(prefix="atest", ttl=60)
    async def fetch(city):
        nonlocal calls
        calls += 1
        return {"city": city}

    with patch.object(cache, "get_client", return_value=None):
        assert asyncio.run(fetch("Goa")) == {"city": "Goa"}
        assert asyncio.run(fetch("Goa")) == {"city": "Goa"}
    assert calls == 2

    with patch.object(cache, "get_client", return_value=fake):
        assert asyncio.run(fetch("Goa")) == {"city": "Goa"}
        assert asyncio.run(fetch("Goa")) == {"city": "Goa"}
    assert calls == 3


def test_read_handles_connection_error_gracefully():
    class BrokenRedis:
        def get(self, key):
            raise redis.ConnectionError("connection lost")

    with patch.object(cache, "get_client", return_value=BrokenRedis()), \
         patch.object(cache, "drop_client") as mock_drop:
        hit, val = cache._read("some_key")
    assert hit is False
    assert val is None
    mock_drop.assert_called_once()
