"""智能体分类体系 — 12 类智能家居智能体类别定义"""

from enum import Enum


class AgentCategory(str, Enum):
    """智能体大类"""
    LIGHTING = "lighting"
    HVAC = "hvac"
    SECURITY = "security"
    SENSOR = "sensor"
    APPLIANCE = "appliance"
    ENTERTAINMENT = "entertainment"
    ENERGY = "energy"
    CURTAIN = "curtain"
    ACTUATOR = "actuator"
    GATEWAY = "gateway"
    ROBOT = "robot"
    HEALTH = "health"


class ComputeCapacity(str, Enum):
    NONE = "none"
    MCU_LOW = "mcu_low"
    MCU_MID = "mcu_mid"
    EDGE_TPU = "edge_tpu"
    CLOUD = "cloud"


class PowerSource(str, Enum):
    BATTERY = "battery"
    MAINS = "mains"
    ENERGY_HARVESTING = "energy_harvesting"
    HYBRID = "hybrid"


class AICapability(str, Enum):
    NONE = "none"
    RULE = "rule"
    ML_LOCAL = "ml_local"
    ML_CLOUD = "ml_cloud"
    LLM_EDGE = "llm_edge"


class FaultTolerance(str, Enum):
    NONE = "none"
    DEGRADE = "degrade"
    SELF_RECOVER = "self_recover"
    REDUNDANT = "redundant"


class ConnectivityType(str, Enum):
    WIFI = "wifi"
    BLE = "ble"
    ZIGBEE = "zigbee"
    THREAD = "thread"
    MATTER = "matter"
    LORA = "lora"
    ZWAVE = "zwave"
    ETHERNET = "ethernet"
    NFC = "nfc"
    INFRARED = "infrared"


class SensingType(str, Enum):
    TEMPERATURE = "temperature"
    HUMIDITY = "humidity"
    MOTION = "motion"
    SMOKE = "smoke"
    LIGHT = "light"
    PRESSURE = "pressure"
    SOUND = "sound"
    GAS = "gas"
    DOOR_WINDOW = "door_window"
    WATER_LEAK = "water_leak"
    VIBRATION = "vibration"
    OCCUPANCY = "occupancy"


class TaskImportance(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"
    BACKGROUND = "background"


class ConflictType(str, Enum):
    RESOURCE = "resource"
    CAPABILITY = "capability"
    TEMPORAL = "temporal"
    SPATIAL = "spatial"
    ENERGY = "energy"


class ResolutionStrategy(str, Enum):
    TEMPORAL_REORDERING = "temporal_reordering"
    RESOURCE_SUBSTITUTION = "resource_substitution"
    CAPABILITY_DELEGATION = "capability_delegation"
    DEGRADED_EXECUTION = "degraded_execution"
    DEFERRED_WAIT = "deferred_wait"


AGENT_CATEGORY_METADATA = {
    AgentCategory.LIGHTING: {
        "display_name": "照明",
        "description": "智能灯具、灯带、开关等照明设备",
        "examples": ["Philips Hue", "Yeelight", "Aqara LED"],
        "key_dimensions": ["actuation_latency_ms", "power_consumption_w", "connectivity"],
    },
    AgentCategory.HVAC: {
        "display_name": "暖通",
        "description": "空调、地暖、新风系统、加湿器等环境调节设备",
        "examples": ["Daikin AC", "Nest Thermostat", "Xiaomi Humidifier"],
        "key_dimensions": ["sensing_precision", "actuation_latency_ms", "power_consumption_w"],
    },
    AgentCategory.SECURITY: {
        "display_name": "安防",
        "description": "摄像头、门锁、门窗传感器、报警器等安防设备",
        "examples": ["Hikvision Camera", "August Smart Lock", "Aqara Door Sensor"],
        "key_dimensions": ["sensing_range_m", "sensing_precision", "local_survivability"],
    },
    AgentCategory.SENSOR: {
        "display_name": "传感",
        "description": "温湿度、PM2.5、人体感应、光照等环境传感器",
        "examples": ["Aqara Temp Sensor", "Xiaomi Motion Sensor", "Bosch Smoke Detector"],
        "key_dimensions": ["sensing_precision", "battery_life_h", "sensing_types"],
    },
    AgentCategory.APPLIANCE: {
        "display_name": "家电",
        "description": "洗衣机、冰箱、电饭煲、扫地机等家用电器",
        "examples": ["Xiaomi Robot Vacuum", "Samsung Fridge", "Midea Washer"],
        "key_dimensions": ["actuation_power_w", "power_consumption_w", "autonomous_decision"],
    },
    AgentCategory.ENTERTAINMENT: {
        "display_name": "影音",
        "description": "电视、音箱、投影仪等娱乐设备",
        "examples": ["Sony TV", "Apple HomePod", "Xiaomi Projector"],
        "key_dimensions": ["voice_interaction", "bandwidth_kbps", "power_consumption_w"],
    },
    AgentCategory.ENERGY: {
        "display_name": "能源",
        "description": "智能插座、电表、光伏逆变器等能源管理设备",
        "examples": ["Xiaomi Smart Plug", "Shelly EM", "Huawei Inverter"],
        "key_dimensions": ["sensing_precision", "actuation_latency_ms", "connectivity"],
    },
    AgentCategory.CURTAIN: {
        "display_name": "遮阳",
        "description": "电动窗帘、百叶窗、卷帘门等遮阳设备",
        "examples": ["Aqara Curtain Motor", "Dooya Motor", "Somfy Blinds"],
        "key_dimensions": ["actuation_precision", "actuation_latency_ms", "power_consumption_w"],
    },
    AgentCategory.ACTUATOR: {
        "display_name": "执行器",
        "description": "电磁阀、继电器、电机等通用执行机构",
        "examples": ["Sonoff Relay", "Generic Solenoid Valve", "Stepper Motor"],
        "key_dimensions": ["actuation_precision", "actuation_latency_ms", "actuation_power_w"],
    },
    AgentCategory.GATEWAY: {
        "display_name": "网关",
        "description": "Zigbee 网关、蓝牙 Mesh 网关等协议转换设备",
        "examples": ["Aqara Hub M3", "Xiaomi Gateway 3", "Conbee II"],
        "key_dimensions": ["connectivity", "mesh_support", "compute_capacity"],
    },
    AgentCategory.ROBOT: {
        "display_name": "机器人",
        "description": "扫地机器人、陪伴机器人等自主移动设备",
        "examples": ["Roborock S8", "Xiaomi CyberDog", "iRobot Roomba"],
        "key_dimensions": ["sensing_range_m", "autonomous_decision", "battery_life_h"],
    },
    AgentCategory.HEALTH: {
        "display_name": "健康",
        "description": "血压计、血氧仪、体脂秤等健康监测设备",
        "examples": ["Omron BP Monitor", "Xiaomi Body Scale", "Apple Watch"],
        "key_dimensions": ["sensing_precision", "battery_life_h", "connectivity"],
    },
}
