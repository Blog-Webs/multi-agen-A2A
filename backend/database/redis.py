"""
AgentVerse — Redis async client
Used for short-term agent memory and caching.
"""
from __future__ import annotations

import json
from typing import Any, Optional

import redis.asyncio as aioredis

from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)

_redis: aioredis.Redis | None = None


def get_redis() -> aioredis.Redis:
    global _redis
    if _redis is None:
        _redis = aioredis.from_url(
            settings.redis_url,
            encoding="utf-8",
            decode_responses=True,
            socket_connect_timeout=5,
        )
    return _redis


async def close_redis() -> None:
    global _redis
    if _redis:
        await _redis.aclose()
        _redis = None
    log.info("Redis connection closed")


class RedisMemoryStore:
    """Thin wrapper around Redis for key-value agent memory operations."""

    def __init__(self, prefix: str = "agentverse"):
        self._r = get_redis()
        self._prefix = prefix

    def _key(self, *parts: str) -> str:
        return ":".join([self._prefix, *parts])

    async def set(self, key: str, value: Any, ttl: int | None = None) -> None:
        k = self._key(key)
        serialised = json.dumps(value, default=str)
        if ttl:
            await self._r.setex(k, ttl, serialised)
        else:
            await self._r.set(k, serialised)

    async def get(self, key: str) -> Any | None:
        raw = await self._r.get(self._key(key))
        if raw is None:
            return None
        return json.loads(raw)

    async def delete(self, key: str) -> None:
        await self._r.delete(self._key(key))

    async def exists(self, key: str) -> bool:
        return bool(await self._r.exists(self._key(key)))

    async def expire(self, key: str, ttl: int) -> None:
        await self._r.expire(self._key(key), ttl)

    async def lpush(self, key: str, *values: Any) -> None:
        serialised = [json.dumps(v, default=str) for v in values]
        await self._r.lpush(self._key(key), *serialised)

    async def lrange(self, key: str, start: int = 0, end: int = -1) -> list[Any]:
        items = await self._r.lrange(self._key(key), start, end)
        return [json.loads(i) for i in items]

    async def publish(self, channel: str, message: Any) -> None:
        await self._r.publish(self._key(channel), json.dumps(message, default=str))

    async def ping(self) -> bool:
        try:
            return await self._r.ping()
        except Exception:
            return False
