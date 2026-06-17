"""能力向量数据模型"""

from typing import Any

from pydantic import BaseModel, Field

from .agent_type import AgentCategory


class CapabilityVector(BaseModel):
    """N 维能力向量，描述单个智能体的能力画像"""

    # 感知维度
    sensing_range_m: float = Field(default=0.0, ge=0, description="感知范围（米）")
    sensing_precision: float = Field(default=0.5, ge=0, le=1, description="感知精度")
    sensing_types: list[str] = Field(default_factory=list, description="感知类型列表")

    # 执行维度
    actuation_precision: float = Field(default=0.5, ge=0, le=1, description="执行精度")
    actuation_latency_ms: int = Field(default=1000, ge=1, description="执行响应延迟（毫秒）")
    actuation_power_w: float = Field(default=0.0, ge=0, description="执行功耗（瓦）")

    # 计算维度
    compute_capacity: str = Field(default="none", description="计算能力等级")
    local_inference: bool = Field(default=False, description="是否支持本地推理")
    memory_kb: int = Field(default=64, ge=1, description="可用内存（KB）")

    # 通信维度
    connectivity: list[str] = Field(default_factory=list, description="支持的通信协议")
    bandwidth_kbps: int = Field(default=100, ge=1, description="通信带宽（Kbps）")
    mesh_support: bool = Field(default=False, description="是否支持Mesh组网")

    # 能量维度
    power_source: str = Field(default="mains", description="供电方式")
    battery_life_h: float = Field(default=0.0, ge=0, description="续航时间（小时）")
    power_consumption_w: float = Field(default=0.0, ge=0, description="平均功耗（瓦）")

    # 智能维度
    ai_capability: str = Field(default="none", description="AI能力等级")
    autonomous_decision: bool = Field(default=False, description="是否具备自主决策能力")
    voice_interaction: bool = Field(default=False, description="是否支持语音交互")

    # 可靠性维度
    availability: float = Field(default=0.99, ge=0.9, le=1.0, description="可用性目标")
    fault_tolerance: str = Field(default="none", description="容错等级")
    local_survivability: bool = Field(default=False, description="脱网是否可本地存活")

    def to_list(self) -> list[float]:
        """展平为数值列表（用于向量运算），枚举/bool/list 类型跳过"""
        numeric = []
        for name in self.model_fields:
            val = getattr(self, name)
            if isinstance(val, (int, float)):
                numeric.append(float(val))
        return numeric

    def to_dict_with_metadata(self, agent_id: str, agent_type: AgentCategory) -> dict[str, Any]:
        return {
            "agent_id": agent_id,
            "agent_type": agent_type.value,
            "vector": self.model_dump(),
            "numeric_vector": self.to_list(),
        }


class NormalizedCapabilityVector(BaseModel):
    """归一化后的能力向量，所有维度值 ∈ [0, 1]"""

    agent_id: str
    agent_type: AgentCategory
    original: CapabilityVector
    normalized: dict[str, float]

    def __getitem__(self, key: str) -> float:
        return self.normalized[key]

    def keys(self):
        return self.normalized.keys()

    def values(self):
        return self.normalized.values()


class AgentCapabilityRecord(BaseModel):
    """智能体能力完整记录"""
    agent_id: str
    agent_name: str
    agent_type: AgentCategory
    brand: str = ""
    model: str = ""
    capability: CapabilityVector
    normalized: NormalizedCapabilityVector | None = None
    registered_at: str = ""
    updated_at: str = ""
