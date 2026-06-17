"""Capability registry backed by memory, SQLModel, and Redis cache."""

from __future__ import annotations

from contextlib import suppress
from datetime import datetime
import logging
import time

from sqlmodel import select

from bisheng.core.cache.redis_manager import get_redis_client
from bisheng.core.database import get_async_db_session
from bisheng.database.models.multi_agent import CapabilityVector as CapabilityVectorORM

from ..models.agent_type import AgentCategory
from ..models.capability import AgentCapabilityRecord, CapabilityVector, NormalizedCapabilityVector
from ..models.dimension import DIMENSION_DEFINITIONS
from .normalizer import find_best_match, normalize_with_id

logger = logging.getLogger(__name__)

_CACHE_KEY_PREFIX = "multi_agent:capability:"
_CACHE_EXPIRATION_SECONDS = 24 * 60 * 60


class CapabilityRegistry:
    """Registry for agent capabilities.

    Memory stays the hot path for vector matching. API write paths use the async
    methods so records are also persisted to DB and cached in Redis when Redis is
    available. Redis failures are intentionally non-fatal.
    """

    def __init__(self):
        self._records: dict[str, AgentCapabilityRecord] = {}
        self._normalized: dict[str, NormalizedCapabilityVector] = {}
        self._loaded_from_db = False

    def register(
        self,
        agent_id: str,
        agent_name: str,
        agent_type: AgentCategory,
        capability: CapabilityVector,
        brand: str = "",
        model: str = "",
    ) -> AgentCapabilityRecord:
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        normalized = normalize_with_id(agent_id, agent_type, capability)
        record = AgentCapabilityRecord(
            agent_id=agent_id,
            agent_name=agent_name,
            agent_type=agent_type,
            brand=brand,
            model=model,
            capability=capability,
            normalized=normalized,
            registered_at=now,
            updated_at=now,
        )
        self._upsert_memory(record)
        return record

    async def aregister(
        self,
        agent_id: str,
        agent_name: str,
        agent_type: AgentCategory,
        capability: CapabilityVector,
        brand: str = "",
        model: str = "",
        protocol: str = "",
        template_id: str = "",
    ) -> AgentCapabilityRecord:
        now = time.strftime("%Y-%m-%dT%H:%M:%S")
        record = AgentCapabilityRecord(
            agent_id=agent_id,
            agent_name=agent_name,
            agent_type=agent_type,
            brand=brand,
            model=model,
            capability=capability,
            normalized=normalize_with_id(agent_id, agent_type, capability),
            registered_at=now,
            updated_at=now,
        )
        await self._persist_record(record, protocol=protocol, template_id=template_id)
        self._upsert_memory(record)
        await self._cache_record(record)
        return record

    def get(self, agent_id: str) -> AgentCapabilityRecord | None:
        return self._records.get(agent_id)

    async def aget(self, agent_id: str) -> AgentCapabilityRecord | None:
        record = self.get(agent_id)
        if record:
            return record

        record = await self._get_from_cache(agent_id)
        if record:
            self._upsert_memory(record)
            return record

        record = await self._get_from_db(agent_id)
        if record:
            self._upsert_memory(record)
            await self._cache_record(record)
        return record

    def update(self, agent_id: str, capability: CapabilityVector) -> AgentCapabilityRecord | None:
        record = self._records.get(agent_id)
        if not record:
            return None
        record.capability = capability
        record.normalized = normalize_with_id(agent_id, record.agent_type, capability)
        record.updated_at = time.strftime("%Y-%m-%dT%H:%M:%S")
        self._upsert_memory(record)
        return record

    async def aupdate(self, agent_id: str, capability: CapabilityVector) -> AgentCapabilityRecord | None:
        record = await self.aget(agent_id)
        if not record:
            return None
        record.capability = capability
        record.normalized = normalize_with_id(agent_id, record.agent_type, capability)
        record.updated_at = time.strftime("%Y-%m-%dT%H:%M:%S")
        await self._persist_record(record)
        self._upsert_memory(record)
        await self._cache_record(record)
        return record

    def unregister(self, agent_id: str) -> bool:
        if agent_id not in self._records:
            return False
        del self._records[agent_id]
        self._normalized.pop(agent_id, None)
        return True

    async def aunregister(self, agent_id: str) -> bool:
        deleted_from_db = await self._delete_from_db(agent_id)
        deleted_from_memory = self.unregister(agent_id)
        await self._delete_from_cache(agent_id)
        return deleted_from_memory or deleted_from_db

    def search(
        self,
        target: CapabilityVector,
        top_k: int = 10,
        weights: dict[str, float] | None = None,
    ) -> list[tuple[AgentCapabilityRecord, float]]:
        if not self._normalized:
            return []

        query_norm = normalize_with_id("_query", AgentCategory.SENSOR, target)
        matches = find_best_match(query_norm, list(self._normalized.values()), top_k, weights)
        result: list[tuple[AgentCapabilityRecord, float]] = []
        for agent_id, score in matches:
            record = self._records.get(agent_id)
            if record:
                result.append((record, score))
        return result

    async def asearch(
        self,
        target: CapabilityVector,
        top_k: int = 10,
        weights: dict[str, float] | None = None,
    ) -> list[tuple[AgentCapabilityRecord, float]]:
        await self._ensure_loaded_from_db()
        return self.search(target, top_k=top_k, weights=weights)

    def search_by_type(
        self,
        agent_type: AgentCategory,
        target: CapabilityVector | None = None,
        top_k: int = 10,
    ) -> list[tuple[AgentCapabilityRecord, float]]:
        candidates = {
            agent_id: record
            for agent_id, record in self._records.items()
            if record.agent_type == agent_type
        }
        if not target:
            return [(record, 1.0) for record in candidates.values()][:top_k]

        candidate_norms = [self._normalized[agent_id] for agent_id in candidates]
        query_norm = normalize_with_id("_query", agent_type, target)
        matches = find_best_match(query_norm, candidate_norms, top_k)
        return [(candidates[agent_id], score) for agent_id, score in matches if agent_id in candidates]

    async def asearch_by_type(
        self,
        agent_type: AgentCategory,
        target: CapabilityVector | None = None,
        top_k: int = 10,
    ) -> list[tuple[AgentCapabilityRecord, float]]:
        await self._ensure_loaded_from_db()
        return self.search_by_type(agent_type, target=target, top_k=top_k)

    def list_all(self) -> list[AgentCapabilityRecord]:
        return list(self._records.values())

    async def alist_all(self) -> list[AgentCapabilityRecord]:
        await self._ensure_loaded_from_db()
        return self.list_all()

    def count(self) -> int:
        return len(self._records)

    async def acount(self) -> int:
        await self._ensure_loaded_from_db()
        return self.count()

    def get_dimensions(self) -> list[dict]:
        return [dimension.model_dump() for dimension in DIMENSION_DEFINITIONS]

    def get_categories(self) -> list[dict]:
        from ..models.agent_type import AGENT_CATEGORY_METADATA

        return [{"value": category.value, **metadata} for category, metadata in AGENT_CATEGORY_METADATA.items()]

    def _upsert_memory(self, record: AgentCapabilityRecord) -> None:
        self._records[record.agent_id] = record
        if record.normalized:
            self._normalized[record.agent_id] = record.normalized

    async def _ensure_loaded_from_db(self) -> None:
        if self._loaded_from_db:
            return

        try:
            async with get_async_db_session() as session:
                result = await session.exec(select(CapabilityVectorORM))
                for row in result.all():
                    self._upsert_memory(self._record_from_orm(row))
            self._loaded_from_db = True
        except Exception as exc:
            logger.warning("Failed to load capability registry from DB: %s", exc)

    async def _persist_record(
        self,
        record: AgentCapabilityRecord,
        protocol: str = "",
        template_id: str = "",
    ) -> None:
        normalized = record.normalized or normalize_with_id(record.agent_id, record.agent_type, record.capability)

        async with get_async_db_session() as session:
            row = await session.get(CapabilityVectorORM, record.agent_id)
            if not row:
                row = CapabilityVectorORM(agent_id=record.agent_id)

            row.agent_name = record.agent_name
            row.agent_type = record.agent_type.value
            row.brand = record.brand
            row.model = record.model
            if protocol:
                row.protocol = protocol
            if template_id:
                row.template_id = template_id
            row.capability = record.capability.model_dump(mode="json")
            row.normalized = normalized.model_dump(mode="json")
            row.numeric_vector = record.capability.to_list()
            row.status = "online"

            session.add(row)
            await session.commit()

    async def _get_from_db(self, agent_id: str) -> AgentCapabilityRecord | None:
        try:
            async with get_async_db_session() as session:
                row = await session.get(CapabilityVectorORM, agent_id)
                return self._record_from_orm(row) if row else None
        except Exception as exc:
            logger.warning("Failed to read capability record %s from DB: %s", agent_id, exc)
            return None

    async def _delete_from_db(self, agent_id: str) -> bool:
        async with get_async_db_session() as session:
            row = await session.get(CapabilityVectorORM, agent_id)
            if not row:
                return False
            await session.delete(row)
            await session.commit()
            return True

    async def _cache_record(self, record: AgentCapabilityRecord) -> None:
        with suppress(Exception):
            redis_client = await get_redis_client()
            await redis_client.aset(
                self._cache_key(record.agent_id),
                record.model_dump(mode="json"),
                expiration=_CACHE_EXPIRATION_SECONDS,
            )

    async def _get_from_cache(self, agent_id: str) -> AgentCapabilityRecord | None:
        with suppress(Exception):
            redis_client = await get_redis_client()
            cached = await redis_client.aget(self._cache_key(agent_id))
            if cached:
                return self._record_from_dict(cached)
        return None

    async def _delete_from_cache(self, agent_id: str) -> None:
        with suppress(Exception):
            redis_client = await get_redis_client()
            await redis_client.adelete(self._cache_key(agent_id))

    @staticmethod
    def _cache_key(agent_id: str) -> str:
        return f"{_CACHE_KEY_PREFIX}{agent_id}"

    def _record_from_orm(self, row: CapabilityVectorORM) -> AgentCapabilityRecord:
        capability = CapabilityVector(**(row.capability or {}))
        agent_type = AgentCategory(row.agent_type)
        normalized = normalize_with_id(row.agent_id, agent_type, capability)
        return AgentCapabilityRecord(
            agent_id=row.agent_id,
            agent_name=row.agent_name,
            agent_type=agent_type,
            brand=row.brand or "",
            model=row.model or "",
            capability=capability,
            normalized=normalized,
            registered_at=self._format_datetime(row.registered_at),
            updated_at=self._format_datetime(row.updated_at),
        )

    def _record_from_dict(self, data: dict) -> AgentCapabilityRecord:
        capability = CapabilityVector(**data.get("capability", {}))
        agent_type = AgentCategory(data["agent_type"])
        normalized = normalize_with_id(data["agent_id"], agent_type, capability)
        return AgentCapabilityRecord(
            agent_id=data["agent_id"],
            agent_name=data["agent_name"],
            agent_type=agent_type,
            brand=data.get("brand", ""),
            model=data.get("model", ""),
            capability=capability,
            normalized=normalized,
            registered_at=data.get("registered_at", ""),
            updated_at=data.get("updated_at", ""),
        )

    @staticmethod
    def _format_datetime(value: datetime | None) -> str:
        return value.isoformat() if value else ""


registry = CapabilityRegistry()
