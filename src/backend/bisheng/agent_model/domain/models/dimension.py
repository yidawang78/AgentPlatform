"""能力维度定义 — 7 大类 22 个维度的能力向量空间"""

from enum import Enum

from pydantic import BaseModel, Field


class DimensionCategory(str, Enum):
    SENSING = "sensing"
    ACTUATION = "actuation"
    COMPUTATION = "computation"
    CONNECTIVITY = "connectivity"
    ENERGY = "energy"
    INTELLIGENCE = "intelligence"
    RELIABILITY = "reliability"


class DimensionType(str, Enum):
    FLOAT = "float"
    INT = "int"
    BOOL = "bool"
    ENUM = "enum"
    LIST = "list"


class CapabilityDimensionDef(BaseModel):
    """单个能力维度的元数据定义"""
    name: str
    display_name: str
    category: DimensionCategory
    dim_type: DimensionType
    range_min: float = 0.0
    range_max: float = 1.0
    unit: str = ""
    description: str = ""
    enum_values: list[str] | None = None
    weight: float = Field(default=1.0, ge=0.0, le=10.0)


DIMENSION_DEFINITIONS: list[CapabilityDimensionDef] = [
    # ---- 感知维度 ----
    CapabilityDimensionDef(
        name="sensing_range_m", display_name="感知范围", category=DimensionCategory.SENSING,
        dim_type=DimensionType.FLOAT, range_min=0, range_max=100, unit="m",
        description="最大感知覆盖半径（米）"),
    CapabilityDimensionDef(
        name="sensing_precision", display_name="感知精度", category=DimensionCategory.SENSING,
        dim_type=DimensionType.FLOAT, range_min=0, range_max=1, unit="",
        description="感知测量精度，1.0=实验室级别"),
    CapabilityDimensionDef(
        name="sensing_types", display_name="感知类型", category=DimensionCategory.SENSING,
        dim_type=DimensionType.LIST, unit="",
        description="支持的感知类型列表"),

    # ---- 执行维度 ----
    CapabilityDimensionDef(
        name="actuation_precision", display_name="执行精度", category=DimensionCategory.ACTUATION,
        dim_type=DimensionType.FLOAT, range_min=0, range_max=1, unit="",
        description="动作执行的控制精度"),
    CapabilityDimensionDef(
        name="actuation_latency_ms", display_name="执行延迟", category=DimensionCategory.ACTUATION,
        dim_type=DimensionType.INT, range_min=1, range_max=10000, unit="ms",
        description="从接收指令到开始执行的最大延迟"),
    CapabilityDimensionDef(
        name="actuation_power_w", display_name="执行功率", category=DimensionCategory.ACTUATION,
        dim_type=DimensionType.FLOAT, range_min=0, range_max=10000, unit="W",
        description="执行机构额定功率"),

    # ---- 计算维度 ----
    CapabilityDimensionDef(
        name="compute_capacity", display_name="计算能力", category=DimensionCategory.COMPUTATION,
        dim_type=DimensionType.ENUM, unit="",
        enum_values=["none", "mcu_low", "mcu_mid", "edge_tpu", "cloud"],
        description="板上计算能力等级"),
    CapabilityDimensionDef(
        name="local_inference", display_name="本地推理", category=DimensionCategory.COMPUTATION,
        dim_type=DimensionType.BOOL, unit="",
        description="是否支持本地 ML 推理"),
    CapabilityDimensionDef(
        name="memory_kb", display_name="内存", category=DimensionCategory.COMPUTATION,
        dim_type=DimensionType.INT, range_min=1, range_max=1048576, unit="KB",
        description="可用内存"),

    # ---- 通信维度 ----
    CapabilityDimensionDef(
        name="connectivity", display_name="通信协议", category=DimensionCategory.CONNECTIVITY,
        dim_type=DimensionType.LIST, unit="",
        description="支持的通信协议列表"),
    CapabilityDimensionDef(
        name="bandwidth_kbps", display_name="通信带宽", category=DimensionCategory.CONNECTIVITY,
        dim_type=DimensionType.INT, range_min=1, range_max=10000000, unit="Kbps",
        description="最大通信带宽"),
    CapabilityDimensionDef(
        name="mesh_support", display_name="Mesh组网", category=DimensionCategory.CONNECTIVITY,
        dim_type=DimensionType.BOOL, unit="",
        description="是否支持 Mesh 自组网"),

    # ---- 能量维度 ----
    CapabilityDimensionDef(
        name="power_source", display_name="供电方式", category=DimensionCategory.ENERGY,
        dim_type=DimensionType.ENUM, unit="",
        enum_values=["battery", "mains", "energy_harvesting", "hybrid"],
        description="主要供电方式"),
    CapabilityDimensionDef(
        name="battery_life_h", display_name="续航时间", category=DimensionCategory.ENERGY,
        dim_type=DimensionType.FLOAT, range_min=0, range_max=87600, unit="h",
        description="单次充电/换电后的典型续航"),
    CapabilityDimensionDef(
        name="power_consumption_w", display_name="平均功耗", category=DimensionCategory.ENERGY,
        dim_type=DimensionType.FLOAT, range_min=0, range_max=10000, unit="W",
        description="正常运行时的平均功耗"),

    # ---- 智能维度 ----
    CapabilityDimensionDef(
        name="ai_capability", display_name="AI能力", category=DimensionCategory.INTELLIGENCE,
        dim_type=DimensionType.ENUM, unit="",
        enum_values=["none", "rule", "ml_local", "ml_cloud", "llm_edge"],
        description="AI 能力等级"),
    CapabilityDimensionDef(
        name="autonomous_decision", display_name="自主决策", category=DimensionCategory.INTELLIGENCE,
        dim_type=DimensionType.BOOL, unit="",
        description="是否具备离线自主决策能力"),
    CapabilityDimensionDef(
        name="voice_interaction", display_name="语音交互", category=DimensionCategory.INTELLIGENCE,
        dim_type=DimensionType.BOOL, unit="",
        description="是否支持语音交互"),

    # ---- 可靠性维度 ----
    CapabilityDimensionDef(
        name="availability", display_name="可用性目标", category=DimensionCategory.RELIABILITY,
        dim_type=DimensionType.FLOAT, range_min=0.9, range_max=0.99999, unit="",
        description="设计可用性（如 0.999 = 99.9%）"),
    CapabilityDimensionDef(
        name="fault_tolerance", display_name="容错等级", category=DimensionCategory.RELIABILITY,
        dim_type=DimensionType.ENUM, unit="",
        enum_values=["none", "degrade", "self_recover", "redundant"],
        description="故障容忍与恢复能力"),
    CapabilityDimensionDef(
        name="local_survivability", display_name="本地存活", category=DimensionCategory.RELIABILITY,
        dim_type=DimensionType.BOOL, unit="",
        description="脱网后是否可独立运行"),
]
