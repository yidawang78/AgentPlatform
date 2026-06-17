"""设备到智能体映射工厂

将设备的品牌/型号/原始参数映射为标准能力向量。
优先匹配品牌模版库，未命中时通过协议适配器推断。
"""

from ..models.capability import CapabilityVector, AgentCapabilityRecord
from ..models.agent_type import AgentCategory
from ...adapters.base import DeviceProfile, ProtocolAdapter, MQTTAdapter, ZigbeeAdapter, ModbusAdapter
from ...adapters.templates import get_template, TEMPLATES


ADAPTERS: list[ProtocolAdapter] = [MQTTAdapter(), ZigbeeAdapter(), ModbusAdapter()]


def get_adapter(protocol: str) -> ProtocolAdapter | None:
    for a in ADAPTERS:
        if a.supports(protocol):
            return a
    return None


def register_adapter(adapter: ProtocolAdapter):
    ADAPTERS.append(adapter)


def map_device(profile: DeviceProfile, agent_type: AgentCategory | None = None) -> AgentCapabilityRecord:
    """将设备档案映射为智能体能力记录"""
    # 1. 尝试品牌模版精确匹配
    if profile.brand and profile.model:
        template = get_template(profile.brand, profile.model)
        if template:
            return AgentCapabilityRecord(
                agent_id="",
                agent_name=f"{profile.brand} {profile.model}",
                agent_type=agent_type or _infer_category(template),
                brand=profile.brand,
                model=profile.model,
                capability=template,
            )

    # 2. 通过协议适配器推断
    adapter = get_adapter(profile.protocol)
    if adapter:
        capability = adapter.extract_capability(profile)
        return AgentCapabilityRecord(
            agent_id="",
            agent_name=f"{profile.brand or 'Unknown'} {profile.model or 'Device'}",
            agent_type=agent_type or _infer_category(capability),
            brand=profile.brand,
            model=profile.model,
            capability=capability,
        )

    # 3. 回退到默认能力向量
    return AgentCapabilityRecord(
        agent_id="",
        agent_name=f"{profile.brand or 'Unknown'} {profile.model or 'Device'}",
        agent_type=agent_type or AgentCategory.SENSOR,
        brand=profile.brand,
        model=profile.model,
        capability=CapabilityVector(),
    )


def register_brand_templates(template_list: list[tuple[str, str, AgentCategory, CapabilityVector]]):
    """批量注册品牌模版"""
    TEMPLATES.extend(template_list)


def _infer_category(capability: CapabilityVector) -> AgentCategory:
    """从能力向量推断智能体类别"""
    if capability.voice_interaction and capability.local_inference and capability.compute_capacity == "edge_tpu":
        return AgentCategory.ENTERTAINMENT
    if "door_window" in capability.sensing_types:
        return AgentCategory.SECURITY
    if capability.sensing_range_m > 20:
        return AgentCategory.SECURITY
    if capability.ai_capability in ("ml_local", "llm_edge") and capability.autonomous_decision:
        if capability.sensing_range_m > 5:
            return AgentCategory.ROBOT
        return AgentCategory.APPLIANCE
    if "zigbee" in capability.connectivity and capability.mesh_support and capability.compute_capacity != "none":
        return AgentCategory.GATEWAY
    if capability.actuation_latency_ms < 100 and capability.actuation_precision > 0.9:
        if capability.actuation_power_w > 1000:
            return AgentCategory.ACTUATOR
        return AgentCategory.ENERGY
    if capability.battery_life_h > 4000 and capability.power_consumption_w < 0.01:
        return AgentCategory.SENSOR
    if capability.actuation_latency_ms < 200 and "light" in capability.sensing_types:
        return AgentCategory.LIGHTING
    if capability.sensing_types and "temperature" in capability.sensing_types:
        return AgentCategory.HVAC
    return AgentCategory.SENSOR
