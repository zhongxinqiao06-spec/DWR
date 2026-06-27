#!/usr/bin/python
# -*- coding: utf-8 -*-

import time
from typing import Any

from redis.asyncio import Redis
from sqlalchemy import false, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from apps.deal.agent_config import models as agent_models
from apps.deal.data import models as data_models
from apps.deal.workbench import models as workbench_models


class RagService:
    def __init__(self, db: AsyncSession, redis: Redis | None = None):
        self.db = db
        self.redis = redis

    async def search(
        self,
        query: str,
        profile_id: int | None = None,
        collection_ids: list[int] | None = None,
        project_id: int | None = None,
        run_id: int | None = None,
        run_code: str | None = None,
    ) -> dict[str, Any]:
        started = time.perf_counter()
        profile = await self.db.get(agent_models.DealRagProfile, profile_id) if profile_id else None
        top_k = profile.top_k if profile and profile.top_k else 5
        collection_ids = [int(item) for item in (collection_ids or []) if str(item).isdigit()] or self._collection_ids(profile)
        if not collection_ids:
            rows = (
                await self.db.scalars(
                    select(data_models.DealVectorCollection)
                    .where(data_models.DealVectorCollection.is_delete == false())
                    .order_by(data_models.DealVectorCollection.id.asc())
                    .limit(5)
                )
            ).all()
            collection_ids = [item.id for item in rows]

        hits = await self._search_mysql(query, collection_ids, top_k)
        if self.redis:
            hits = await self._fill_redis_text(hits)

        latency_ms = int((time.perf_counter() - started) * 1000)
        rag_run = workbench_models.DealRagRun(
            run_id=run_id,
            run_code=run_code,
            profile_id=profile_id,
            project_id=project_id,
            query_text=query[:500],
            collection_ids_json=collection_ids,
            hits_json=hits,
            latency_ms=latency_ms,
            retrieval_backend="redis_kv_mysql_fallback",
        )
        self.db.add(rag_run)
        await self.db.flush()
        return {"hits": hits, "latency_ms": latency_ms, "rag_run_id": rag_run.id}

    @staticmethod
    def pack_context(hits: list[dict[str, Any]]) -> str:
        lines = []
        for index, hit in enumerate(hits, start=1):
            lines.append(f"[{index}] {hit.get('text') or hit.get('text_preview') or ''}")
        return "\n".join(lines)

    @staticmethod
    def _collection_ids(profile: agent_models.DealRagProfile | None) -> list[int]:
        if not profile or not profile.collection_ids_json:
            return []
        value = profile.collection_ids_json
        if isinstance(value, dict):
            value = value.get("ids") or value.get("collection_ids") or []
        return [int(item) for item in value if str(item).isdigit()]

    async def _search_mysql(self, query: str, collection_ids: list[int], top_k: int) -> list[dict[str, Any]]:
        terms = [item.strip() for item in query.replace("，", " ").replace(",", " ").split() if item.strip()]
        sql = select(data_models.DealVectorChunkMeta).where(
            data_models.DealVectorChunkMeta.is_delete == false(),
            data_models.DealVectorChunkMeta.collection_id.in_(collection_ids),
        )
        if terms:
            sql = sql.where(or_(*[data_models.DealVectorChunkMeta.text_preview.like(f"%{term}%") for term in terms]))
        rows = (
            await self.db.scalars(
                sql.order_by(data_models.DealVectorChunkMeta.id.asc()).limit(max(1, int(top_k)))
            )
        ).all()
        return [
            {
                "chunk_id": row.id,
                "collection_id": row.collection_id,
                "document_id": row.document_id,
                "chunk_key": row.chunk_key,
                "text_preview": row.text_preview,
                "text": row.text_preview,
                "metadata_json": row.metadata_json,
                "score": 1.0 / index,
            }
            for index, row in enumerate(rows, start=1)
        ]

    async def _fill_redis_text(self, hits: list[dict[str, Any]]) -> list[dict[str, Any]]:
        for hit in hits:
            chunk_key = hit.get("chunk_key")
            if not chunk_key:
                continue
            try:
                text = await self.redis.hget(chunk_key, "text")
                metadata_json = await self.redis.hget(chunk_key, "metadata_json")
            except Exception:  # noqa: BLE001
                continue
            if text:
                hit["text"] = text
            if metadata_json:
                hit["metadata_json_raw"] = metadata_json
        return hits
