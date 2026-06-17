"""端边协同多智能体模块数据库模型"""

from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, Float, Integer, String, Text, text
from sqlmodel import Field, JSON

from bisheng.common.models.base import SQLModelSerializable
from bisheng.database.base import uuid_hex


def _created_time_column() -> Column:
    return Column(DateTime, nullable=False, index=True, server_default=text("CURRENT_TIMESTAMP"))


def _updated_time_column() -> Column:
    return Column(
        DateTime,
        nullable=True,
        server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP"),
    )


class AgentType(SQLModelSerializable, table=True):
    """智能体分类表"""

    __tablename__ = "agent_type"

    id: Optional[int] = Field(default=None, primary_key=True)
    category: str = Field(sa_column=Column(String(64), nullable=False, unique=True, index=True))
    name: str = Field(sa_column=Column(String(128), nullable=False))
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    brands: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    examples: Optional[list[dict]] = Field(default=None, sa_column=Column(JSON))
    extra_schema: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    is_active: bool = Field(default=True, index=True)
    create_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    update_time: Optional[datetime] = Field(default=None, sa_column=_updated_time_column())


class CapabilityDimension(SQLModelSerializable, table=True):
    """能力维度定义表"""

    __tablename__ = "capability_dimension"

    id: Optional[int] = Field(default=None, primary_key=True)
    dimension_key: str = Field(sa_column=Column(String(128), nullable=False, unique=True, index=True))
    category: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    name: str = Field(sa_column=Column(String(128), nullable=False))
    value_type: str = Field(sa_column=Column(String(32), nullable=False, index=True))
    min_value: Optional[float] = Field(default=None, sa_column=Column(Float))
    max_value: Optional[float] = Field(default=None, sa_column=Column(Float))
    unit: Optional[str] = Field(default=None, sa_column=Column(String(32)))
    enum_options: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    list_options: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    weight: float = Field(default=1.0, ge=0.0)
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    is_dynamic: bool = Field(default=False, index=True)
    is_active: bool = Field(default=True, index=True)
    create_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    update_time: Optional[datetime] = Field(default=None, sa_column=_updated_time_column())


class CapabilityVector(SQLModelSerializable, table=True):
    """智能体能力向量表"""

    __tablename__ = "capability_vector"

    agent_id: str = Field(sa_column=Column(String(128), primary_key=True))
    agent_name: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    agent_type: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    brand: Optional[str] = Field(default=None, sa_column=Column(String(64), index=True))
    model: Optional[str] = Field(default=None, sa_column=Column(String(128), index=True))
    protocol: Optional[str] = Field(default=None, sa_column=Column(String(32), index=True))
    capability: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    normalized: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    numeric_vector: Optional[list[float]] = Field(default=None, sa_column=Column(JSON))
    template_id: Optional[str] = Field(default=None, sa_column=Column(String(64), index=True))
    status: str = Field(default="online", sa_column=Column(String(32), nullable=False, index=True))
    extra_data: Optional[dict] = Field(default=None, sa_column=Column("metadata", JSON))
    registered_at: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    updated_at: Optional[datetime] = Field(default=None, sa_column=_updated_time_column())


class DeviceProfileTemplate(SQLModelSerializable, table=True):
    """品牌设备能力模板表"""

    __tablename__ = "device_profile_template"

    template_id: str = Field(default_factory=uuid_hex, sa_column=Column(String(64), primary_key=True))
    template_name: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    agent_type: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    brand: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    model: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    protocol: str = Field(sa_column=Column(String(32), nullable=False, index=True))
    capability_template: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    raw_mapping: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    default_config: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    version: str = Field(default="1.0", sa_column=Column(String(32), nullable=False))
    is_active: bool = Field(default=True, index=True)
    create_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    update_time: Optional[datetime] = Field(default=None, sa_column=_updated_time_column())


class SemanticMessageLog(SQLModelSerializable, table=True):
    """SMP 语义消息日志表"""

    __tablename__ = "semantic_message_log"

    id: Optional[int] = Field(default=None, primary_key=True)
    msg_id: str = Field(sa_column=Column(String(64), nullable=False, unique=True, index=True))
    source_agent: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    target_agent: Optional[str] = Field(default=None, sa_column=Column(String(128), index=True))
    intent: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    action: Optional[str] = Field(default=None, sa_column=Column(String(64), index=True))
    priority: str = Field(default="medium", sa_column=Column(String(16), nullable=False, index=True))
    message: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    context: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    payload_size: Optional[int] = Field(default=None, sa_column=Column(Integer))
    compression_ratio: Optional[float] = Field(default=None, sa_column=Column(Float))
    status: str = Field(default="created", sa_column=Column(String(32), nullable=False, index=True))
    created_at: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    expires_at: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True, index=True))


class PetriNetSnapshot(SQLModelSerializable, table=True):
    """Petri 网快照表"""

    __tablename__ = "petri_net_snapshot"

    snapshot_id: str = Field(default_factory=uuid_hex, sa_column=Column(String(64), primary_key=True))
    name: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    scenario_id: Optional[str] = Field(default=None, sa_column=Column(String(128), index=True))
    places: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    transitions: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    arcs: list[dict] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    marking: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    cytoscape: Optional[list[dict]] = Field(default=None, sa_column=Column(JSON))
    node_count: int = Field(default=0, ge=0, sa_column=Column(Integer, nullable=False))
    conflict_count: int = Field(default=0, ge=0, sa_column=Column(Integer, nullable=False))
    status: str = Field(default="active", sa_column=Column(String(32), nullable=False, index=True))
    create_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())


class ConflictEvent(SQLModelSerializable, table=True):
    """冲突事件表"""

    __tablename__ = "conflict_event"

    conflict_id: str = Field(default_factory=uuid_hex, sa_column=Column(String(64), primary_key=True))
    conflict_type: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    task_ids: list[str] = Field(default_factory=list, sa_column=Column(JSON, nullable=False))
    agents_involved: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    resource_keys: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    description: Optional[str] = Field(default=None, sa_column=Column(Text))
    severity: str = Field(default="medium", sa_column=Column(String(16), nullable=False, index=True))
    resolved: bool = Field(default=False, index=True)
    resolution_strategy: Optional[str] = Field(default=None, sa_column=Column(String(64), index=True))
    resolution_detail: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    detected_at: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    resolved_at: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True, index=True))


class SelfHealingEvent(SQLModelSerializable, table=True):
    """自愈事件表"""

    __tablename__ = "self_healing_event"

    event_id: str = Field(default_factory=uuid_hex, sa_column=Column(String(64), primary_key=True))
    fault_type: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    agent_id: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    task_id: Optional[str] = Field(default=None, sa_column=Column(String(128), index=True))
    affected_tasks: Optional[list[str]] = Field(default=None, sa_column=Column(JSON))
    phase: str = Field(default="detected", sa_column=Column(String(32), nullable=False, index=True))
    action: Optional[str] = Field(default=None, sa_column=Column(String(64), index=True))
    checkpoint: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    result: Optional[str] = Field(default=None, sa_column=Column(Text))
    success: bool = Field(default=False, index=True)
    latency_ms: Optional[int] = Field(default=None, sa_column=Column(Integer))
    fault_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    resolved_at: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, nullable=True, index=True))


class MetricsRecord(SQLModelSerializable, table=True):
    """多智能体调度效果度量表"""

    __tablename__ = "metrics_record"

    id: Optional[int] = Field(default=None, primary_key=True)
    metric_name: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    metric_category: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    value: float = Field(sa_column=Column(Float, nullable=False))
    unit: Optional[str] = Field(default=None, sa_column=Column(String(32)))
    labels: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    dimensions: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    experiment_group: Optional[str] = Field(default=None, sa_column=Column(String(64), index=True))
    scenario_id: Optional[str] = Field(default=None, sa_column=Column(String(128), index=True))
    recorded_at: Optional[datetime] = Field(default=None, sa_column=_created_time_column())


class MultiAgentSimulationSession(SQLModelSerializable, table=True):
    """多智能体仿真会话表"""

    __tablename__ = "multi_agent_simulation_session"

    session_id: str = Field(default_factory=uuid_hex, sa_column=Column(String(64), primary_key=True))
    scenario_name: str = Field(default="acceptance", sa_column=Column(String(128), nullable=False, index=True))
    status: str = Field(default="ready", sa_column=Column(String(32), nullable=False, index=True))
    network_mode: str = Field(default="online", sa_column=Column(String(32), nullable=False, index=True))
    current_weights: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    current_snapshot: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    event_seq: int = Field(default=0, ge=0, sa_column=Column(Integer, nullable=False))
    create_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
    update_time: Optional[datetime] = Field(default=None, sa_column=_updated_time_column())


class MultiAgentSimulationEvent(SQLModelSerializable, table=True):
    """多智能体仿真事件回放表"""

    __tablename__ = "multi_agent_simulation_event"

    event_id: str = Field(default_factory=uuid_hex, sa_column=Column(String(64), primary_key=True))
    session_id: str = Field(sa_column=Column(String(64), nullable=False, index=True))
    event_seq: int = Field(default=0, ge=0, sa_column=Column(Integer, nullable=False, index=True))
    event_type: str = Field(sa_column=Column(String(128), nullable=False, index=True))
    payload: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    result: dict = Field(default_factory=dict, sa_column=Column(JSON, nullable=False))
    create_time: Optional[datetime] = Field(default=None, sa_column=_created_time_column())
