"""
AgentVerse — Qdrant vector database client
Used for long-term semantic memory via OpenAI text-embedding-3-large.
"""
from __future__ import annotations

import uuid
from typing import Any

from qdrant_client import AsyncQdrantClient
from qdrant_client.http.models import (
    Distance,
    FieldCondition,
    Filter,
    MatchValue,
    PointStruct,
    VectorParams,
)

from core.config import settings
from core.logging import get_logger

log = get_logger(__name__)

_client: AsyncQdrantClient | None = None


def get_qdrant_client() -> AsyncQdrantClient:
    global _client
    if _client is None:
        kwargs: dict[str, Any] = {"url": settings.qdrant_url}
        if settings.qdrant_api_key:
            kwargs["api_key"] = settings.qdrant_api_key
        _client = AsyncQdrantClient(**kwargs)
    return _client


async def close_qdrant() -> None:
    global _client
    if _client:
        await _client.close()
        _client = None
    log.info("Qdrant connection closed")


async def ensure_collection(
    collection_name: str | None = None,
    vector_size: int | None = None,
) -> None:
    """Create the Qdrant collection if it does not already exist."""
    name = collection_name or settings.qdrant_collection_name
    size = vector_size or settings.openai_embedding_dimensions
    client = get_qdrant_client()

    existing = {c.name for c in await client.get_collections()}
    if name not in existing:
        await client.create_collection(
            collection_name=name,
            vectors_config=VectorParams(size=size, distance=Distance.COSINE),
        )
        log.info("Qdrant collection created", collection=name, vector_size=size)


async def upsert_vectors(
    vectors: list[list[float]],
    payloads: list[dict[str, Any]],
    ids: list[str] | None = None,
    collection_name: str | None = None,
) -> list[str]:
    """Upsert vectors with associated payloads. Returns list of point IDs."""
    name = collection_name or settings.qdrant_collection_name
    client = get_qdrant_client()
    point_ids = ids or [str(uuid.uuid4()) for _ in vectors]
    points = [
        PointStruct(id=pid, vector=vec, payload=payload)
        for pid, vec, payload in zip(point_ids, vectors, payloads)
    ]
    await client.upsert(collection_name=name, points=points)
    return point_ids


async def search_vectors(
    query_vector: list[float],
    top_k: int | None = None,
    filter_conditions: dict[str, Any] | None = None,
    collection_name: str | None = None,
) -> list[dict[str, Any]]:
    """Similarity search. Returns list of {id, score, payload} dicts."""
    name = collection_name or settings.qdrant_collection_name
    k = top_k or settings.semantic_memory_top_k
    client = get_qdrant_client()

    qdrant_filter: Filter | None = None
    if filter_conditions:
        conditions = [
            FieldCondition(key=key, match=MatchValue(value=val))
            for key, val in filter_conditions.items()
        ]
        qdrant_filter = Filter(must=conditions)

    results = await client.search(
        collection_name=name,
        query_vector=query_vector,
        limit=k,
        query_filter=qdrant_filter,
        with_payload=True,
    )
    return [
        {"id": str(r.id), "score": r.score, "payload": r.payload}
        for r in results
    ]


async def delete_vectors(point_ids: list[str], collection_name: str | None = None) -> None:
    name = collection_name or settings.qdrant_collection_name
    client = get_qdrant_client()
    await client.delete(collection_name=name, points_selector=point_ids)
