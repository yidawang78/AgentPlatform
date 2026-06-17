"""协议适配器抽象基类与三种协议实现"""

from abc import ABC, abstractmethod

from ..domain.models.capability import CapabilityVector


class DeviceProfile:
    """设备原始参数档案"""
    brand: str
    model: str
    protocol: str
    raw_params: dict

    def __init__(self, brand: str, model: str, protocol: str, **raw_params):
        self.brand = brand
        self.model = model
        self.protocol = protocol
        self.raw_params = raw_params


class ProtocolAdapter(ABC):
    """协议适配器抽象 — 将设备原始参数映射为标准能力向量"""

    protocol_name: str

    @abstractmethod
    def extract_capability(self, profile: DeviceProfile) -> CapabilityVector:
        """从设备档案提取能力向量"""
        ...

    def supports(self, protocol: str) -> bool:
        return protocol.lower() == self.protocol_name.lower()


class MQTTAdapter(ProtocolAdapter):
    """MQTT 协议适配器

    典型 MQTT 设备的 raw_params:
      - topic_structure: 主题层级结构
      - qos: 服务质量等级
      - payload_format: json | binary | text
      - report_interval_s: 上报间隔
      - device_class: sensor | actuator | gateway
      - power_supply: battery | mains
      - capabilities: [list of declared capabilities]
    """

    protocol_name = "mqtt"

    def extract_capability(self, profile: DeviceProfile) -> CapabilityVector:
        p = profile.raw_params
        caps = p.get("capabilities", [])

        return CapabilityVector(
            sensing_precision=self._qos_to_precision(p.get("qos", 0)),
            sensing_types=[c for c in caps if c in ("temperature", "humidity", "motion",
                                                       "smoke", "light", "door_window")],
            actuation_latency_ms=p.get("report_interval_s", 30) * 1000,
            actuation_precision=0.8 if "actuator" in caps or p.get("device_class") == "actuator" else 0.0,
            compute_capacity="none" if p.get("local_compute") else "mcu_low",
            local_inference=bool(p.get("local_inference", False)),
            memory_kb=p.get("memory_kb", 64),
            connectivity=["wifi"],
            bandwidth_kbps=p.get("bandwidth_kbps", 100),
            mesh_support=False,
            power_source="battery" if p.get("power_supply") == "battery" else "mains",
            battery_life_h=float(p.get("battery_life_h", 0)),
            power_consumption_w=float(p.get("power_w", 0.1)),
            ai_capability="none",
            autonomous_decision=False,
            voice_interaction=False,
            availability=0.99,
            fault_tolerance="none",
            local_survivability=True,
        )

    @staticmethod
    def _qos_to_precision(qos: int) -> float:
        return {0: 0.5, 1: 0.8, 2: 0.95}.get(qos, 0.5)


class ZigbeeAdapter(ProtocolAdapter):
    """Zigbee 协议适配器

    典型 Zigbee 设备的 raw_params:
      - device_id: Zigbee 设备 ID
      - cluster_id: 功能簇 ID
      - device_type: router | end_device | coordinator
      - manufacturer: 制造商
      - power_source: battery | mains
      - endpoints: [端点列表]
      - clusters_in: [输入簇]
      - clusters_out: [输出簇]
    """

    protocol_name = "zigbee"

    # Zigbee 簇 → 感知类型映射
    CLUSTER_SENSING_MAP = {
        0x0402: "temperature",
        0x0405: "humidity",
        0x0406: "motion",
        0x0400: "light",
        0x0500: "door_window",
        0x000C: "pressure",
    }

    def extract_capability(self, profile: DeviceProfile) -> CapabilityVector:
        p = profile.raw_params
        clusters = p.get("clusters_in", []) + p.get("clusters_out", [])
        device_type = p.get("device_type", "end_device")
        is_router = device_type == "router"
        is_end_device = device_type == "end_device"

        sensing_types = list({self.CLUSTER_SENSING_MAP.get(c) for c in clusters
                              if c in self.CLUSTER_SENSING_MAP})

        return CapabilityVector(
            sensing_range_m=50.0 if is_router else 10.0,
            sensing_precision=0.9,
            sensing_types=sensing_types,
            actuation_precision=0.85 if any(c not in self.CLUSTER_SENSING_MAP for c in clusters) else 0.0,
            actuation_latency_ms=200 if is_end_device else 50,
            actuation_power_w=0.05 if is_end_device else 0.5,
            compute_capacity="mcu_low",
            local_inference=False,
            memory_kb=256 if is_router else 128,
            connectivity=["zigbee"],
            bandwidth_kbps=250,  # Zigbee 3.0 标称速率
            mesh_support=True,
            power_source="battery" if p.get("power_source") == "battery" else "mains",
            battery_life_h=float(p.get("battery_life_h", 8760 if is_end_device else 0)),
            power_consumption_w=0.05 if is_end_device else 0.8,
            ai_capability="none",
            autonomous_decision=False,
            voice_interaction=False,
            availability=0.995,
            fault_tolerance="degrade" if is_router else "none",
            local_survivability=True,
        )


class ModbusAdapter(ProtocolAdapter):
    """Modbus 协议适配器（RS-485）

    典型 Modbus 设备的 raw_params:
      - slave_id: 从站地址
      - baud_rate: 波特率
      - register_map: {register: {name, type, unit, range}}
      - device_type: meter | relay | sensor | actuator
      - power_supply: mains | loop_powered
    """

    protocol_name = "modbus"

    REGISTER_SENSING_MAP = {
        "temperature": "temperature",
        "humidity": "humidity",
        "current": "energy",
        "voltage": "energy",
        "power": "energy",
        "energy": "energy",
        "pressure": "pressure",
        "flow": "energy",
    }

    def extract_capability(self, profile: DeviceProfile) -> CapabilityVector:
        p = profile.raw_params
        register_map: dict = p.get("register_map", {})
        device_type = p.get("device_type", "sensor")

        sensing_types = list({
            self.REGISTER_SENSING_MAP.get(reg.get("name", "").lower())
            for reg in register_map.values()
            if reg.get("name", "").lower() in self.REGISTER_SENSING_MAP
        })

        return CapabilityVector(
            sensing_range_m=0.0,
            sensing_precision=0.95 if device_type == "meter" else 0.7,
            sensing_types=sensing_types,
            actuation_precision=0.9 if device_type in ("relay", "actuator") else 0.0,
            actuation_latency_ms=int(p.get("baud_rate", 9600) and 200),
            actuation_power_w=5.0 if device_type == "actuator" else 0.5,
            compute_capacity="none",
            local_inference=False,
            memory_kb=16,
            connectivity=["ethernet"],  # RS-485 通过网关接入
            bandwidth_kbps=p.get("baud_rate", 9600) // 1000,
            mesh_support=False,
            power_source="mains" if p.get("power_supply") != "loop_powered" else "energy_harvesting",
            battery_life_h=0.0,
            power_consumption_w=float(p.get("power_consumption_w", 3.0)),
            ai_capability="none",
            autonomous_decision=False,
            voice_interaction=False,
            availability=0.999,
            fault_tolerance="none",
            local_survivability=False,
        )
