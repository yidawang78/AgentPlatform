"""Local semantic routing for mesh agents.

This module keeps routing in-process for the current Phase 2 implementation.
It can be backed by Redis/DB later without changing the public decision model.
"""

import time
from collections import OrderedDict, defaultdict
from dataclasses import dataclass, field
from typing import Any

from pydantic import BaseModel, Field

from ..models.message import SemanticIntent, SemanticMessage
from .mesh import DecentralizedMesh, NeighborInfo


ACTION_TYPE_HINTS = {
    "turn_on": ["lighting", "actuator"],
    "turn_off": ["lighting", "actuator"],
    "dim": ["lighting", "curtain"],
    "set_temperature": ["hvac"],
    "scene_activate": ["gateway", "lighting", "hvac", "security", "curtain"],
    "scene_deactivate": ["gateway", "lighting", "hvac", "security", "curtain"],
    "arm_security": ["security", "gateway"],
    "disarm_security": ["security", "gateway"],
    "report": ["gateway"],
}


class RouteCandidate(BaseModel):
    agent_id: str
    agent_type: str = ""
    address: str = ""
    score: float = Field(default=0.0, ge=0.0, le=1.0)
    reason: str = ""
    estimated_latency_ms: int = Field(default=50, ge=1)
    capabilities_summary: dict[str, Any] = Field(default_factory=dict)


class RouteDecision(BaseModel):
    decision_id: str
    action: str
    target: str = ""
    selected_agent_ids: list[str] = Field(default_factory=list)
    candidates: list[RouteCandidate] = Field(default_factory=list)
    multicast: bool = False
    from_cache: bool = False
    cache_key: str = ""
    confidence: float = Field(default=0.0, ge=0.0, le=1.0)
    created_at_ms: int = Field(default_factory=lambda: int(time.time() * 1000))
    ttl_ms: int = 30_000


@dataclass
class SemanticRouter:
    """Route semantic intents to the best local mesh agents."""

    mesh: DecentralizedMesh
    cache_size: int = 256
    cache_ttl_ms: int = 30_000
    _route_cache: OrderedDict[str, tuple[int, RouteDecision]] = field(default_factory=OrderedDict)
    _history_scores: dict[str, dict[str, float]] = field(default_factory=lambda: defaultdict(dict))

    def route_intent(
        self,
        intent: SemanticIntent,
        multicast: bool = False,
        top_k: int = 3,
        required_capabilities: dict[str, float] | None = None,
    ) -> RouteDecision:
        cache_key = self._cache_key(intent, multicast, required_capabilities)
        cached = self._get_cache(cache_key)
        if cached:
            cached.from_cache = True
            return cached

        candidates = self._rank_candidates(intent, required_capabilities)
        limit = max(1, top_k if multicast else 1)
        selected = candidates[:limit]

        decision = RouteDecision(
            decision_id=f"route_{int(time.time() * 1000)}",
            action=intent.action,
            target=intent.target,
            selected_agent_ids=[c.agent_id for c in selected],
            candidates=candidates[: max(top_k, 5)],
            multicast=multicast,
            cache_key=cache_key,
            confidence=selected[0].score if selected else 0.0,
            ttl_ms=self.cache_ttl_ms,
        )
        self._set_cache(cache_key, decision)
        return decision

    def route_message(
        self,
        message: SemanticMessage,
        multicast: bool = False,
        top_k: int = 3,
    ) -> RouteDecision:
        intent = SemanticIntent(
            action=message.action or message.intent,
            target=message.target,
            parameters=message.parameters,
            context=message.reason,
            confidence=message.confidence,
        )
        return self.route_intent(intent, multicast=multicast, top_k=top_k)

    def record_feedback(self, action: str, agent_id: str, success: bool, latency_ms: int = 50) -> None:
        current = self._history_scores[action].get(agent_id, 0.5)
        latency_score = max(0.0, min(1.0, 1.0 - latency_ms / 1000.0))
        outcome = (1.0 if success else 0.0) * 0.7 + latency_score * 0.3
        self._history_scores[action][agent_id] = current * 0.8 + outcome * 0.2
        self._route_cache.clear()

    def cache_stats(self) -> dict[str, int]:
        return {"size": len(self._route_cache), "capacity": self.cache_size}

    def clear_cache(self) -> None:
        self._route_cache.clear()

    def _rank_candidates(
        self,
        intent: SemanticIntent,
        required_capabilities: dict[str, float] | None,
    ) -> list[RouteCandidate]:
        topology = self.mesh.form_mesh()
        peers = list(topology.neighbors.values())
        if not peers and self.mesh.agent_id:
            peers = [
                NeighborInfo(
                    agent_id=self.mesh.agent_id,
                    agent_type=self.mesh.agent_type,
                    address=f"{self.mesh.agent_id}.local:{self.mesh.port}",
                    capabilities_summary={},
                    signal_strength=1.0,
                    hop_count=0,
                    mesh_role="gateway" if self.mesh.agent_type == "gateway" else "peer",
                )
            ]

        candidates: list[RouteCandidate] = []
        for peer in peers:
            score, reason = self._score_peer(peer, intent, required_capabilities)
            if score <= 0:
                continue
            candidates.append(
                RouteCandidate(
                    agent_id=peer.agent_id,
                    agent_type=peer.agent_type,
                    address=peer.address,
                    score=score,
                    reason=reason,
                    estimated_latency_ms=max(5, 15 + peer.hop_count * 12 + int((1 - peer.signal_strength) * 80)),
                    capabilities_summary=peer.capabilities_summary,
                )
            )

        candidates.sort(key=lambda c: c.score, reverse=True)
        return candidates

    def _score_peer(
        self,
        peer: NeighborInfo,
        intent: SemanticIntent,
        required_capabilities: dict[str, float] | None,
    ) -> tuple[float, str]:
        score = 0.0
        reasons: list[str] = []

        hinted_types = ACTION_TYPE_HINTS.get(intent.action, [])
        if peer.agent_type in hinted_types:
            score += 0.35
            reasons.append("action_type")
        elif not hinted_types:
            score += 0.15
            reasons.append("generic_action")

        target = intent.target.lower()
        if target and (target in peer.agent_id.lower() or target in peer.agent_type.lower()):
            score += 0.25
            reasons.append("target_match")

        caps = peer.capabilities_summary or {}
        capability_score = self._capability_score(caps, required_capabilities)
        score += capability_score * 0.2
        if capability_score > 0:
            reasons.append("capability_match")

        score += max(0.0, min(1.0, peer.signal_strength)) * 0.1
        score += max(0.0, min(1.0, self._history_scores[intent.action].get(peer.agent_id, 0.5))) * 0.1

        if peer.is_gateway and intent.action.startswith("scene_"):
            score += 0.1
            reasons.append("gateway_scene")

        return min(1.0, score), ",".join(reasons) or "fallback"

    @staticmethod
    def _capability_score(caps: dict[str, Any], required: dict[str, float] | None) -> float:
        if not required:
            return 0.5 if caps else 0.0
        if not caps:
            return 0.0
        hits = 0.0
        total = 0.0
        for name, minimum in required.items():
            total += 1.0
            value = caps.get(name)
            if isinstance(value, bool):
                hits += 1.0 if value else 0.0
            elif isinstance(value, (int, float)):
                hits += 1.0 if value >= minimum else max(0.0, value / max(minimum, 1e-6))
            elif value:
                hits += 1.0
        return hits / total if total else 0.0

    def _get_cache(self, key: str) -> RouteDecision | None:
        item = self._route_cache.get(key)
        if not item:
            return None
        created_at, decision = item
        if int(time.time() * 1000) - created_at > self.cache_ttl_ms:
            self._route_cache.pop(key, None)
            return None
        self._route_cache.move_to_end(key)
        return decision.model_copy(deep=True)

    def _set_cache(self, key: str, decision: RouteDecision) -> None:
        self._route_cache[key] = (int(time.time() * 1000), decision.model_copy(deep=True))
        self._route_cache.move_to_end(key)
        while len(self._route_cache) > self.cache_size:
            self._route_cache.popitem(last=False)

    @staticmethod
    def _cache_key(
        intent: SemanticIntent,
        multicast: bool,
        required_capabilities: dict[str, float] | None,
    ) -> str:
        params = tuple(sorted((intent.parameters or {}).items()))
        required = tuple(sorted((required_capabilities or {}).items()))
        return f"{intent.action}|{intent.target}|{params}|{required}|{multicast}"
