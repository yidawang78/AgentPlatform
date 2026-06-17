"""品牌设备能力模版库 — 12 类智能体 × 20 套预置模版

每套模版以 (brand, model) 为 key，存储标准 CapabilityVector。
包含品牌真实参数，用于自动映射和跨品牌相似度对比验证。
"""

from ..domain.models.capability import CapabilityVector
from ..domain.models.agent_type import AgentCategory


BrandTemplate = tuple[str, str, AgentCategory, CapabilityVector]


TEMPLATES: list[BrandTemplate] = [
    # ===== 照明 lighting =====
    ("Philips", "Hue White Ambiance",
     AgentCategory.LIGHTING,
     CapabilityVector(
         actuation_latency_ms=100, actuation_precision=0.95,
         power_consumption_w=9.0, connectivity=["zigbee"],
         bandwidth_kbps=250, mesh_support=True,
         power_source="mains", availability=0.995,
         local_survivability=True, voice_interaction=True,
         sensing_types=["light"],
     )),
    ("Yeelight", "YLDP06YL",
     AgentCategory.LIGHTING,
     CapabilityVector(
         actuation_latency_ms=150, actuation_precision=0.90,
         power_consumption_w=8.5, connectivity=["wifi"],
         bandwidth_kbps=54000, mesh_support=False,
         power_source="mains", availability=0.99,
         local_survivability=False, voice_interaction=True,
         sensing_types=["light"],
     )),

    # ===== 暖通 hvac =====
    ("Daikin", "FTXM25R",
     AgentCategory.HVAC,
     CapabilityVector(
         sensing_precision=0.85, sensing_types=["temperature", "humidity"],
         sensing_range_m=0.5,
         actuation_latency_ms=500, actuation_precision=0.90,
         actuation_power_w=1200, power_consumption_w=800,
         connectivity=["wifi"], bandwidth_kbps=100,
         power_source="mains", availability=0.995,
         local_survivability=True, compute_capacity="mcu_low",
         memory_kb=512,
     )),
    ("Google", "Nest Thermostat 3rd Gen",
     AgentCategory.HVAC,
     CapabilityVector(
         sensing_precision=0.90, sensing_types=["temperature", "humidity", "motion", "occupancy"],
         sensing_range_m=5.0,
         actuation_latency_ms=300, actuation_precision=0.88,
         actuation_power_w=5, power_consumption_w=3,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="mains", availability=0.995,
         local_survivability=True, compute_capacity="mcu_mid",
         memory_kb=1024, autonomous_decision=True, ai_capability="rule",
     )),

    # ===== 安防 security =====
    ("Hikvision", "DS-2CD2087G2-L",
     AgentCategory.SECURITY,
     CapabilityVector(
         sensing_range_m=30.0, sensing_precision=0.95,
         sensing_types=["motion"],
         actuation_latency_ms=50, actuation_precision=0.0,
         power_consumption_w=6.5, connectivity=["ethernet", "wifi"],
         bandwidth_kbps=100000, mesh_support=False,
         power_source="mains", availability=0.999,
         fault_tolerance="degrade", local_survivability=True,
         compute_capacity="edge_tpu", local_inference=True,
         memory_kb=262144, ai_capability="ml_local",
         autonomous_decision=True,
     )),
    ("Aqara", "Door Sensor DW-S03D",
     AgentCategory.SECURITY,
     CapabilityVector(
         sensing_range_m=0.05, sensing_precision=0.99,
         sensing_types=["door_window"],
         actuation_latency_ms=100, actuation_precision=0.0,
         power_consumption_w=0.001, connectivity=["zigbee"],
         bandwidth_kbps=250, mesh_support=False,
         power_source="battery", battery_life_h=17520,
         availability=0.999, fault_tolerance="none",
         local_survivability=True, compute_capacity="none",
         memory_kb=64,
     )),

    # ===== 传感 sensor =====
    ("Xiaomi", "Mi Temp Humidity Monitor 2",
     AgentCategory.SENSOR,
     CapabilityVector(
         sensing_precision=0.80, sensing_types=["temperature", "humidity"],
         sensing_range_m=0.1,
         power_consumption_w=0.0005, connectivity=["ble"],
         bandwidth_kbps=100, mesh_support=False,
         power_source="battery", battery_life_h=8760,
         availability=0.99, fault_tolerance="none",
         local_survivability=True, compute_capacity="none",
         memory_kb=16,
     )),
    ("Bosch", "Smoke Detector FCP-500",
     AgentCategory.SENSOR,
     CapabilityVector(
         sensing_precision=0.99, sensing_types=["smoke", "temperature"],
         sensing_range_m=8.0,
         actuation_latency_ms=50, actuation_precision=0.0,
         power_consumption_w=0.005, connectivity=["ethernet"],
         bandwidth_kbps=10, mesh_support=False,
         power_source="mains", availability=0.9999,
         fault_tolerance="self_recover", local_survivability=True,
         compute_capacity="mcu_low", memory_kb=128,
     )),

    # ===== 家电 appliance =====
    ("Roborock", "S8 Pro Ultra",
     AgentCategory.APPLIANCE,
     CapabilityVector(
         sensing_range_m=10.0, sensing_precision=0.90,
         sensing_types=["motion", "light"],
         actuation_latency_ms=200, actuation_precision=0.85,
         actuation_power_w=60, power_consumption_w=50,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="battery", battery_life_h=3.0,
         availability=0.99, fault_tolerance="degrade",
         local_survivability=True, compute_capacity="edge_tpu",
         local_inference=True, memory_kb=524288,
         ai_capability="ml_local", autonomous_decision=True,
         voice_interaction=True,
     )),
    ("Samsung", "Family Hub RS64T5F01B4",
     AgentCategory.APPLIANCE,
     CapabilityVector(
         sensing_precision=0.85, sensing_types=["temperature"],
         actuation_latency_ms=500, actuation_precision=0.80,
         actuation_power_w=200, power_consumption_w=150,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="mains", availability=0.995,
         local_survivability=False, compute_capacity="mcu_mid",
         memory_kb=262144, voice_interaction=True,
     )),

    # ===== 影音 entertainment =====
    ("Apple", "HomePod 2",
     AgentCategory.ENTERTAINMENT,
     CapabilityVector(
         sensing_precision=0.0, sensing_types=[],
         actuation_latency_ms=100, actuation_precision=1.0,
         power_consumption_w=20, connectivity=["wifi"],
         bandwidth_kbps=200000, mesh_support=False,
         power_source="mains", availability=0.995,
         local_survivability=False, compute_capacity="edge_tpu",
         local_inference=True, memory_kb=1048576,
         ai_capability="llm_edge", autonomous_decision=True,
         voice_interaction=True,
     )),
    ("Sony", "XR-65A95L",
     AgentCategory.ENTERTAINMENT,
     CapabilityVector(
         sensing_range_m=0.0, sensing_precision=0.0,
         actuation_latency_ms=50, actuation_precision=0.95,
         power_consumption_w=180, connectivity=["wifi", "ethernet"],
         bandwidth_kbps=200000, mesh_support=False,
         power_source="mains", availability=0.995,
         local_survivability=False, compute_capacity="edge_tpu",
         local_inference=True, memory_kb=2097152,
         ai_capability="ml_cloud", autonomous_decision=False,
         voice_interaction=True,
     )),

    # ===== 能源 energy =====
    ("Shelly", "EM",
     AgentCategory.ENERGY,
     CapabilityVector(
         sensing_precision=0.95, sensing_types=["energy"],
         actuation_latency_ms=50, actuation_precision=0.98,
         actuation_power_w=1.0, power_consumption_w=0.5,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="mains", availability=0.999,
         local_survivability=True, compute_capacity="mcu_low",
         memory_kb=256,
     )),
    ("Xiaomi", "Smart Plug 3",
     AgentCategory.ENERGY,
     CapabilityVector(
         sensing_precision=0.90, sensing_types=["energy"],
         actuation_latency_ms=150, actuation_precision=0.95,
         actuation_power_w=3680, power_consumption_w=0.8,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="mains", availability=0.99,
         local_survivability=False, compute_capacity="none",
         memory_kb=64,
     )),

    # ===== 遮阳 curtain =====
    ("Aqara", "Curtain Motor C2",
     AgentCategory.CURTAIN,
     CapabilityVector(
         actuation_latency_ms=300, actuation_precision=0.90,
         actuation_power_w=12, power_consumption_w=1.0,
         connectivity=["zigbee"], bandwidth_kbps=250,
         mesh_support=True, power_source="mains",
         battery_life_h=0.0, availability=0.995,
         local_survivability=True, compute_capacity="none",
         memory_kb=64,
     )),
    ("Somfy", "Sonesse 40 RTS",
     AgentCategory.CURTAIN,
     CapabilityVector(
         actuation_latency_ms=200, actuation_precision=0.95,
         actuation_power_w=15, power_consumption_w=0.5,
         connectivity=["infrared"], bandwidth_kbps=1,
         mesh_support=False, power_source="battery",
         battery_life_h=4380, availability=0.999,
         local_survivability=True, compute_capacity="none",
         memory_kb=32,
     )),

    # ===== 执行器 actuator =====
    ("Sonoff", "Basic R4",
     AgentCategory.ACTUATOR,
     CapabilityVector(
         actuation_latency_ms=50, actuation_precision=0.99,
         actuation_power_w=2200, power_consumption_w=0.5,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="mains", availability=0.999,
         local_survivability=False, compute_capacity="mcu_low",
         memory_kb=256,
     )),
    ("Shelly", "Plus 1",
     AgentCategory.ACTUATOR,
     CapabilityVector(
         actuation_latency_ms=30, actuation_precision=0.99,
         actuation_power_w=3500, power_consumption_w=0.5,
         connectivity=["wifi"], bandwidth_kbps=54000,
         power_source="mains", availability=0.999,
         local_survivability=True, compute_capacity="mcu_low",
         memory_kb=512, sensing_types=["energy"],
         sensing_precision=0.95,
     )),

    # ===== 网关 gateway =====
    ("Aqara", "Hub M3",
     AgentCategory.GATEWAY,
     CapabilityVector(
         connectivity=["zigbee", "wifi", "ble", "matter", "thread", "infrared"],
         bandwidth_kbps=100000, mesh_support=True,
         power_source="mains", power_consumption_w=5.0,
         availability=0.999, fault_tolerance="degrade",
         local_survivability=True, compute_capacity="edge_tpu",
         local_inference=True, memory_kb=524288,
         ai_capability="ml_local", autonomous_decision=True,
     )),
    ("Xiaomi", "Gateway 3",
     AgentCategory.GATEWAY,
     CapabilityVector(
         connectivity=["zigbee", "wifi", "ble"],
         bandwidth_kbps=100000, mesh_support=True,
         power_source="mains", power_consumption_w=3.0,
         availability=0.995, fault_tolerance="degrade",
         local_survivability=True, compute_capacity="mcu_mid",
         memory_kb=262144,
     )),
]


def get_template(brand: str, model: str) -> CapabilityVector | None:
    for b, m, _, cap in TEMPLATES:
        if b.lower() == brand.lower() and m.lower() == model.lower():
            return cap
    return None


def get_templates_by_category(category: AgentCategory) -> list[BrandTemplate]:
    return [(b, m, c, cap) for b, m, c, cap in TEMPLATES if c == category]


def get_all_templates() -> list[BrandTemplate]:
    return list(TEMPLATES)
