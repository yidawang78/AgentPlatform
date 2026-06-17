"""Offline local coordination engine for semantic mesh agents."""

import time
import uuid
from dataclasses import dataclass, field
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field

from ..models.message import SemanticIntent, SemanticMessage
from .mesh import DecentralizedMesh
from .router import RouteDecision, SemanticRouter


class NetworkMode(str, Enum):
    ONLINE = "online"
    DEGRADED = "degraded"
    OFFLINE = "offline"


class LocalSOP(BaseModel):
    sop_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    name: str
    trigger_intents: list[str] = Field(default_factory=list)
    actions: list[dict[str, Any]] = Field(default_factory=list)
    priority: int = Field(default=50, ge=0, le=100)
    enabled: bool = True
    updated_at_ms: int = Field(default_factory=lambda: int(time.time() * 1000))


class CoordinationResult(BaseModel):
    result_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    mode: NetworkMode
    intent_action: str
    route: RouteDecision | None = None
    sop_id: str = ""
    actions: list[dict[str, Any]] = Field(default_factory=list)
    queued_for_sync: bool = False
    created_at_ms: int = Field(default_factory=lambda: int(time.time() * 1000))


class SyncRecord(BaseModel):
    record_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    action: str
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at_ms: int = Field(default_factory=lambda: int(time.time() * 1000))
    synced: bool = False
    synced_at_ms: int = 0


@dataclass
class LocalCoordinationEngine:
    """Keep semantic coordination usable while the upstream network is down."""

    mesh: DecentralizedMesh
    router: SemanticRouter
    offline_threshold_s: float = 5.0
    recovery_sync_deadline_s: float = 30.0
    _last_upstream_heartbeat_ms: int = field(default_factory=lambda: int(time.time() * 1000))
    _mode: NetworkMode = NetworkMode.ONLINE
    _sops: dict[str, LocalSOP] = field(default_factory=dict)
    _sync_queue: list[SyncRecord] = field(default_factory=list)
    _recent_results: list[CoordinationResult] = field(default_factory=list)

    def heartbeat(self, upstream_ok: bool = True) -> NetworkMode:
        now = int(time.time() * 1000)
        if upstream_ok:
            self._last_upstream_heartbeat_ms = now
            self._mode = NetworkMode.ONLINE if self._mode == NetworkMode.ONLINE else NetworkMode.DEGRADED
        else:
            self.check_connectivity(now)
        return self._mode

    def check_connectivity(self, now_ms: int | None = None) -> NetworkMode:
        now = now_ms or int(time.time() * 1000)
        elapsed_ms = now - self._last_upstream_heartbeat_ms
        offline_nodes = self.mesh.check_offline_nodes()
        if elapsed_ms >= self.offline_threshold_s * 1000:
            self._mode = NetworkMode.OFFLINE
        elif offline_nodes:
            self._mode = NetworkMode.DEGRADED
        else:
            self._mode = NetworkMode.ONLINE
        return self._mode

    def register_sop(self, sop: LocalSOP) -> LocalSOP:
        sop.updated_at_ms = int(time.time() * 1000)
        self._sops[sop.sop_id] = sop
        self._sync_queue.append(
            SyncRecord(action="sop_registered", payload={"sop": sop.model_dump(mode="json")})
        )
        return sop

    def remove_sop(self, sop_id: str) -> bool:
        removed = self._sops.pop(sop_id, None)
        if removed:
            self._sync_queue.append(SyncRecord(action="sop_removed", payload={"sop_id": sop_id}))
            return True
        return False

    def coordinate_intent(self, intent: SemanticIntent, multicast: bool = False) -> CoordinationResult:
        mode = self.check_connectivity()
        if mode == NetworkMode.OFFLINE:
            result = self._execute_local_sop(intent)
        else:
            route = self.router.route_intent(intent, multicast=multicast)
            result = CoordinationResult(
                mode=mode,
                intent_action=intent.action,
                route=route,
                queued_for_sync=mode == NetworkMode.DEGRADED,
            )

        self._remember_result(result)
        self._sync_queue.append(
            SyncRecord(action="coordination_result", payload={"result": result.model_dump(mode="json")})
        )
        return result

    def coordinate_message(self, message: SemanticMessage, multicast: bool = False) -> CoordinationResult:
        intent = SemanticIntent(
            action=message.action or message.intent,
            target=message.target,
            parameters=message.parameters,
            context=message.reason,
            confidence=message.confidence,
        )
        return self.coordinate_intent(intent, multicast=multicast)

    def recover_and_sync(self) -> dict[str, Any]:
        self._mode = NetworkMode.ONLINE
        self._last_upstream_heartbeat_ms = int(time.time() * 1000)
        deadline_ms = self._last_upstream_heartbeat_ms + int(self.recovery_sync_deadline_s * 1000)
        synced = 0
        for record in self._sync_queue:
            if record.synced:
                continue
            if int(time.time() * 1000) > deadline_ms:
                break
            record.synced = True
            record.synced_at_ms = int(time.time() * 1000)
            synced += 1
        return {
            "mode": self._mode.value,
            "synced_count": synced,
            "pending_count": len([r for r in self._sync_queue if not r.synced]),
            "deadline_ms": deadline_ms,
        }

    def status(self) -> dict[str, Any]:
        self.check_connectivity()
        return {
            "mode": self._mode.value,
            "last_upstream_heartbeat_ms": self._last_upstream_heartbeat_ms,
            "sop_count": len(self._sops),
            "pending_sync_count": len([r for r in self._sync_queue if not r.synced]),
            "recent_results": [r.model_dump(mode="json") for r in self._recent_results[-10:]],
        }

    def list_sops(self) -> list[LocalSOP]:
        return sorted(self._sops.values(), key=lambda s: s.priority, reverse=True)

    def pending_sync_records(self) -> list[SyncRecord]:
        return [r for r in self._sync_queue if not r.synced]

    def _execute_local_sop(self, intent: SemanticIntent) -> CoordinationResult:
        matches = [
            sop
            for sop in self._sops.values()
            if sop.enabled and (intent.action in sop.trigger_intents or "*" in sop.trigger_intents)
        ]
        matches.sort(key=lambda s: s.priority, reverse=True)
        if not matches:
            return CoordinationResult(
                mode=NetworkMode.OFFLINE,
                intent_action=intent.action,
                actions=[{"type": "degrade", "reason": "no_local_sop", "intent": intent.model_dump(mode="json")}],
                queued_for_sync=True,
            )
        sop = matches[0]
        return CoordinationResult(
            mode=NetworkMode.OFFLINE,
            intent_action=intent.action,
            sop_id=sop.sop_id,
            actions=sop.actions,
            queued_for_sync=True,
        )

    def _remember_result(self, result: CoordinationResult) -> None:
        self._recent_results.append(result)
        if len(self._recent_results) > 100:
            self._recent_results = self._recent_results[-100:]
