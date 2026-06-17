"""语义消息协议（SMP — Semantic Message Protocol）"""

import uuid
import time
from enum import Enum

from pydantic import BaseModel, Field


class MessagePriority(str, Enum):
    HIGH = "high"
    MEDIUM = "medium"
    LOW = "low"


class SemanticMessage(BaseModel):
    """轻量级语义消息，目标 ≤ 500 bytes"""

    # Header（消息标识与路由信息）
    msg_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    source_agent: str = Field(..., description="发送方智能体 ID")
    intent: str = Field(..., description="语义意图类型")
    priority: MessagePriority = Field(default=MessagePriority.MEDIUM)
    timestamp: str = Field(default_factory=lambda: str(int(time.time() * 1000)))
    ttl: int = Field(default=10, ge=1, le=255, description="跳数/秒数生存时间")
    version: str = Field(default="1.0")

    # Body（语义数据）
    action: str = Field(default="report", description="动作类型")
    target: str = Field(default="", description="目标智能体或资源")
    parameters: dict = Field(default_factory=dict, description="动作参数")
    reason: str = Field(default="", description="动作原因（可解释性）")

    # Context（触发上下文）
    trigger_event: str = Field(default="", description="触发事件")
    related_agents: list[str] = Field(default_factory=list, description="相关智能体")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0, description="置信度")

    def estimate_size(self) -> int:
        """估算序列化后的大小（bytes）"""
        return len(self.model_dump_json())

    def is_expired(self, current_time_ms: int | None = None) -> bool:
        ts = int(self.timestamp)
        now = current_time_ms or int(time.time() * 1000)
        return (now - ts) > (self.ttl * 1000)


class SemanticEvent(BaseModel):
    """传感器语义事件 — 原始数据 → 高层语义"""
    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    source_agent: str
    event_type: str = Field(..., description="事件类型")
    description: str = Field(..., description="人类可读的事件描述")
    location: str = Field(default="", description="事件发生位置")
    severity: str = Field(default="info", description="严重程度: info | warning | critical")
    confidence: float = Field(default=0.9, ge=0.0, le=1.0)
    raw_data: dict = Field(default_factory=dict, description="原始数据引用")
    timestamp: str = Field(default_factory=lambda: str(int(time.time() * 1000)))

    def to_message(self) -> SemanticMessage:
        """将事件转换为可路由的语义消息"""
        return SemanticMessage(
            source_agent=self.source_agent,
            intent=self.event_type,
            priority=MessagePriority.HIGH if self.severity == "critical" else MessagePriority.MEDIUM,
            action="report",
            reason=self.description,
            trigger_event=self.event_type,
            confidence=self.confidence,
            parameters={"location": self.location, "severity": self.severity},
        )


class SemanticIntent(BaseModel):
    """用户/上层语义意图 — 自然语言 → 结构化意图"""
    intent_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    action: str
    target: str = ""
    parameters: dict = Field(default_factory=dict)
    context: str = Field(default="", description="上下文说明")
    confidence: float = Field(default=1.0, ge=0.0, le=1.0)

    def to_message(self, source_agent: str) -> SemanticMessage:
        return SemanticMessage(
            source_agent=source_agent,
            intent=self.action,
            action=self.action,
            target=self.target,
            parameters=self.parameters,
            reason=self.context,
            confidence=self.confidence,
        )


# 预定义的家居语义事件类型
EVENT_TYPES = {
    "temperature_high": {"description": "温度过高", "severity": "warning"},
    "temperature_low": {"description": "温度过低", "severity": "warning"},
    "humidity_high": {"description": "湿度过高", "severity": "warning"},
    "humidity_low": {"description": "湿度过低", "severity": "info"},
    "person_detected": {"description": "检测到人员", "severity": "info"},
    "person_left": {"description": "人员离开", "severity": "info"},
    "door_open": {"description": "门已打开", "severity": "warning"},
    "door_closed": {"description": "门已关闭", "severity": "info"},
    "window_open": {"description": "窗户已打开", "severity": "warning"},
    "window_closed": {"description": "窗户已关闭", "severity": "info"},
    "smoke_detected": {"description": "检测到烟雾", "severity": "critical"},
    "water_leak": {"description": "检测到漏水", "severity": "critical"},
    "motion_detected": {"description": "检测到移动", "severity": "info"},
    "light_bright": {"description": "光线过亮", "severity": "info"},
    "light_dim": {"description": "光线过暗", "severity": "info"},
    "energy_overload": {"description": "用电超载", "severity": "critical"},
    "battery_low": {"description": "电量不足", "severity": "warning"},
    "device_offline": {"description": "设备离线", "severity": "warning"},
    "device_online": {"description": "设备上线", "severity": "info"},
    "scene_activate": {"description": "场景激活", "severity": "info"},
    "scene_deactivate": {"description": "场景停用", "severity": "info"},
    "scheduled_task": {"description": "定时任务触发", "severity": "info"},
    "user_command": {"description": "用户指令", "severity": "info"},
    "abnormal_activity": {"description": "异常行为", "severity": "warning"},
}
