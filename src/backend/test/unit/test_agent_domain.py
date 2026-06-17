from bisheng.agent_model.adapters.base import DeviceProfile, MQTTAdapter, ModbusAdapter, ZigbeeAdapter
from bisheng.agent_model.adapters.templates import (
    get_all_templates,
    get_template,
    get_templates_by_category,
)
from bisheng.agent_model.domain.models.agent_type import AgentCategory
from bisheng.agent_model.domain.models.capability import CapabilityVector
from bisheng.agent_model.domain.services.mapper import get_adapter, map_device, register_brand_templates
from bisheng.agent_model.domain.services.normalizer import (
    cosine_similarity,
    euclidean_distance,
    find_best_match,
    normalize,
    normalize_with_id,
    weighted_match,
)


def test_capability_vector_exports_numeric_values_and_metadata():
    vector = CapabilityVector(
        sensing_range_m=25,
        sensing_precision=0.8,
        local_inference=True,
        memory_kb=2048,
        mesh_support=True,
        availability=0.999,
    )

    numeric = vector.to_list()
    metadata = vector.to_dict_with_metadata("agent-1", AgentCategory.SECURITY)

    assert 25.0 in numeric
    assert 2048.0 in numeric
    assert metadata["agent_id"] == "agent-1"
    assert metadata["agent_type"] == "security"
    assert metadata["numeric_vector"] == numeric


def test_normalizer_clamps_enums_booleans_lists_and_similarity_scores():
    vector = CapabilityVector(
        sensing_range_m=200,
        sensing_precision=0.75,
        sensing_types=["temperature", "motion", "unknown"],
        compute_capacity="edge_tpu",
        local_inference=True,
        connectivity=["wifi", "zigbee"],
        mesh_support=True,
        power_source="battery",
        ai_capability="ml_local",
        autonomous_decision=True,
        voice_interaction=False,
        availability=0.99999,
    )
    other = CapabilityVector(
        sensing_range_m=10,
        sensing_precision=0.5,
        sensing_types=["temperature"],
        compute_capacity="mcu_low",
        connectivity=["wifi"],
        availability=0.95,
    )

    normalized = normalize_with_id("agent-1", AgentCategory.SENSOR, vector)
    other_normalized = normalize_with_id("agent-2", AgentCategory.SENSOR, other)

    assert normalized.agent_id == "agent-1"
    assert normalized.agent_type == AgentCategory.SENSOR
    assert normalized["sensing_range_m"] == 1.0
    assert normalized["local_inference"] == 1.0
    assert 0 < normalized["sensing_types"] <= 1
    assert normalized["voice_interaction"] == 0.0

    assert cosine_similarity(normalized, other_normalized) > 0
    assert euclidean_distance(normalized, other_normalized) >= 0
    assert weighted_match(normalized, other_normalized, {"sensing_precision": 3}) <= 1
    assert find_best_match(normalized, [other_normalized, normalized], top_k=1) == [
        ("agent-1", 1.0)
    ]


def test_protocol_adapters_extract_capabilities_from_device_profiles():
    mqtt = MQTTAdapter().extract_capability(
        DeviceProfile(
            "Acme",
            "MQTT Sensor",
            "mqtt",
            qos=2,
            capabilities=["temperature", "actuator"],
            device_class="actuator",
            power_supply="battery",
            battery_life_h=12,
            bandwidth_kbps=256,
        )
    )
    zigbee = ZigbeeAdapter().extract_capability(
        DeviceProfile(
            "Acme",
            "Zigbee Router",
            "zigbee",
            device_type="router",
            clusters_in=[0x0402, 0x0406],
            clusters_out=[0x0006],
        )
    )
    modbus = ModbusAdapter().extract_capability(
        DeviceProfile(
            "Acme",
            "Meter",
            "modbus",
            device_type="meter",
            baud_rate=19200,
            register_map={
                1: {"name": "temperature"},
                2: {"name": "power"},
            },
        )
    )

    assert mqtt.sensing_precision == 0.95
    assert mqtt.actuation_precision == 0.8
    assert mqtt.power_source == "battery"
    assert "temperature" in zigbee.sensing_types
    assert zigbee.mesh_support is True
    assert modbus.bandwidth_kbps == 19
    assert "energy" in modbus.sensing_types


def test_mapper_uses_templates_adapters_and_default_fallbacks():
    templated = map_device(DeviceProfile("Philips", "Hue White Ambiance", "zigbee"))
    adapted = map_device(
        DeviceProfile(
            "Unknown",
            "Router",
            "zigbee",
            device_type="router",
            clusters_in=[0x0402],
        )
    )
    fallback = map_device(DeviceProfile("", "", "unsupported"))

    assert templated.agent_name == "Philips Hue White Ambiance"
    assert templated.agent_type == AgentCategory.LIGHTING
    assert adapted.agent_type == AgentCategory.SECURITY
    assert fallback.agent_type == AgentCategory.SENSOR
    assert fallback.capability == CapabilityVector()
    assert get_adapter("MQTT").protocol_name == "mqtt"
    assert get_adapter("unsupported") is None


def test_template_lookup_and_registration_helpers():
    original_count = len(get_all_templates())
    extra = CapabilityVector(sensing_types=["temperature"])
    register_brand_templates([("Codex", "Temp", AgentCategory.SENSOR, extra)])

    assert len(get_all_templates()) == original_count + 1
    assert get_template("codex", "temp") == extra
    assert any(item[1] == "Temp" for item in get_templates_by_category(AgentCategory.SENSOR))
