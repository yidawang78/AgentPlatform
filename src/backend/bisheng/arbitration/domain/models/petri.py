"""Petri 网数据模型

PetriNet = (P, T, F, W, M0)
  P = {p1, p2, ..., pn}   — 库所集合（资源状态、任务状态、环境条件）
  T = {t1, t2, ..., tm}   — 变迁集合（任务操作、状态变更）
  F ⊆ (P×T) ∪ (T×P)       — 弧（流关系）
  W: F → N                 — 弧权重
  M0: P → N                — 初始标记
"""

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class NodeType(str, Enum):
    PLACE = "place"
    TRANSITION = "transition"


class Place(BaseModel):
    """库所 — 表示资源、状态或条件"""
    id: str
    name: str
    tokens: int = Field(default=0, ge=0, description="当前令牌数")
    capacity: int = Field(default=1, ge=0, description="最大令牌容量，0=无限")
    metadata: dict[str, Any] = Field(default_factory=dict)

    @property
    def is_available(self) -> bool:
        return self.tokens > 0


class Transition(BaseModel):
    """变迁 — 表示操作或状态变更"""
    id: str
    name: str
    priority: float = Field(default=0.0, description="变迁优先级")
    enabled: bool = Field(default=False, description="当前是否可触发")
    metadata: dict[str, Any] = Field(default_factory=dict)

    def can_fire(self, places: dict[str, Place], arcs: list["Arc"]) -> bool:
        """判断变迁是否可触发：所有输入库所的令牌 ≥ 弧权重"""
        for arc in arcs:
            if arc.target == self.id and arc.arc_type == ArcType.PLACE_TO_TRANSITION:
                place = places.get(arc.source)
                if place is None or place.tokens < arc.weight:
                    return False
        return True


class ArcType(str, Enum):
    PLACE_TO_TRANSITION = "pt"
    TRANSITION_TO_PLACE = "tp"


class Arc(BaseModel):
    """弧 — 连接 Place 与 Transition"""
    id: str
    source: str = Field(..., description="源节点 ID")
    target: str = Field(..., description="目标节点 ID")
    arc_type: ArcType
    weight: int = Field(default=1, ge=1)


class PetriNet(BaseModel):
    """Petri 网五元组"""
    places: dict[str, Place] = Field(default_factory=dict)
    transitions: dict[str, Transition] = Field(default_factory=dict)
    arcs: list[Arc] = Field(default_factory=list)

    def add_place(self, place: Place):
        self.places[place.id] = place

    def add_transition(self, transition: Transition):
        self.transitions[transition.id] = transition

    def add_arc(self, arc: Arc):
        self.arcs.append(arc)

    def get_current_marking(self) -> dict[str, int]:
        return {pid: p.tokens for pid, p in self.places.items()}

    def fire_transition(self, t_id: str) -> bool:
        """触发一个变迁：消耗输入令牌，产生输出令牌"""
        trans = self.transitions.get(t_id)
        if not trans:
            return False
        if not trans.can_fire(self.places, self.arcs):
            return False

        # 消耗输入令牌
        for arc in self.arcs:
            if arc.target == t_id and arc.arc_type == ArcType.PLACE_TO_TRANSITION:
                place = self.places[arc.source]
                place.tokens -= arc.weight

        # 产生输出令牌
        for arc in self.arcs:
            if arc.source == t_id and arc.arc_type == ArcType.TRANSITION_TO_PLACE:
                place = self.places[arc.target]
                if place.capacity == 0 or place.tokens < place.capacity:
                    place.tokens += arc.weight

        trans.enabled = False
        return True

    def update_enabled_transitions(self):
        for t in self.transitions.values():
            t.enabled = t.can_fire(self.places, self.arcs)

    def node_count(self) -> int:
        return len(self.places) + len(self.transitions)

    def to_cytoscape(self) -> list[dict]:
        """转换为 CytoScape / React Flow 可视化的节点边列表"""
        elements = []
        for pid, p in self.places.items():
            elements.append({
                "data": {"id": pid, "label": p.name, "type": "place",
                         "tokens": p.tokens, "capacity": p.capacity}})
        for tid, t in self.transitions.items():
            elements.append({
                "data": {"id": tid, "label": t.name, "type": "transition",
                         "enabled": t.enabled, "priority": t.priority}})
        for arc in self.arcs:
            elements.append({
                "data": {"id": arc.id, "source": arc.source, "target": arc.target,
                         "weight": arc.weight, "type": arc.arc_type.value}})
        return elements
