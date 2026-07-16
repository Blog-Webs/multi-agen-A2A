"""
AgentVerse — MongoDB async client via Motor
Used for document storage: file content, agent artifacts, generated outputs.
"""
from __future__ import annotations

from typing import Any

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)

_client: AsyncIOMotorClient | None = None


def get_mongo_client() -> AsyncIOMotorClient:
    global _client
    if _client is None:
        _client = AsyncIOMotorClient(
            settings.mongodb_url,
            serverSelectionTimeoutMS=5000,
            connectTimeoutMS=5000,
        )
    return _client


def get_mongo_db() -> AsyncIOMotorDatabase:
    return get_mongo_client()[settings.mongodb_db]


async def close_mongo() -> None:
    global _client
    if _client:
        _client.close()
        _client = None
    log.info("MongoDB connection closed")


class MongoCollection:
    """Typed wrapper for a MongoDB collection."""

    def __init__(self, collection_name: str):
        self._col = get_mongo_db()[collection_name]

    async def insert_one(self, document: dict[str, Any]) -> str:
        result = await self._col.insert_one(document)
        return str(result.inserted_id)

    async def find_one(self, filter: dict[str, Any]) -> dict[str, Any] | None:
        return await self._col.find_one(filter)

    async def find_many(
        self,
        filter: dict[str, Any],
        limit: int = 100,
        skip: int = 0,
        sort: list[tuple[str, int]] | None = None,
    ) -> list[dict[str, Any]]:
        cursor = self._col.find(filter).skip(skip).limit(limit)
        if sort:
            cursor = cursor.sort(sort)
        return await cursor.to_list(length=limit)

    async def update_one(self, filter: dict[str, Any], update: dict[str, Any]) -> int:
        result = await self._col.update_one(filter, update)
        return result.modified_count

    async def delete_one(self, filter: dict[str, Any]) -> int:
        result = await self._col.delete_one(filter)
        return result.deleted_count

    async def count(self, filter: dict[str, Any] | None = None) -> int:
        return await self._col.count_documents(filter or {})

    async def create_index(self, keys: list[tuple[str, Any]], **kwargs: Any) -> str:
        return await self._col.create_index(keys, **kwargs)

    async def ping(self) -> bool:
        try:
            await get_mongo_client().admin.command("ping")
            return True
        except Exception:
            return False
