"""语义信息提取引擎

将原始传感器数据和自然语言命令转换为结构化语义信息。
支持 20+ 种常见家居语义事件类型。
"""

from typing import Any

from ..models.message import SemanticEvent, SemanticIntent


class SemanticExtractor:
    """语义提取器 — 运行于智能体本地"""

    # 温度阈值
    TEMP_HIGH_C = 28.0
    TEMP_LOW_C = 10.0
    HUMIDITY_HIGH = 0.80
    HUMIDITY_LOW = 0.30

    @classmethod
    def extract_sensor_event(cls, agent_id: str, sensor_type: str,
                             raw_data: dict[str, Any]) -> SemanticEvent | None:
        """从传感器原始数据提取语义事件"""
        if sensor_type == "temperature":
            return cls._extract_temperature(agent_id, raw_data)
        elif sensor_type == "humidity":
            return cls._extract_humidity(agent_id, raw_data)
        elif sensor_type == "motion":
            return cls._extract_motion(agent_id, raw_data)
        elif sensor_type in ("door", "window"):
            return cls._extract_door_window(agent_id, sensor_type, raw_data)
        elif sensor_type == "smoke":
            return cls._extract_smoke(agent_id, raw_data)
        elif sensor_type == "water_leak":
            return cls._extract_water_leak(agent_id, raw_data)
        elif sensor_type == "light":
            return cls._extract_light(agent_id, raw_data)
        elif sensor_type == "energy":
            return cls._extract_energy(agent_id, raw_data)
        elif sensor_type == "battery":
            return cls._extract_battery(agent_id, raw_data)
        return cls._extract_generic(agent_id, sensor_type, raw_data)

    @classmethod
    def _extract_temperature(cls, agent_id: str, data: dict) -> SemanticEvent:
        temp = float(data.get("temperature", data.get("value", 25)))
        location = str(data.get("location", ""))
        if temp > cls.TEMP_HIGH_C:
            return SemanticEvent(
                source_agent=agent_id,
                event_type="temperature_high",
                description=f"{location}温度偏高({temp}°C)",
                location=location,
                severity="warning",
                raw_data=data,
            )
        elif temp < cls.TEMP_LOW_C:
            return SemanticEvent(
                source_agent=agent_id,
                event_type="temperature_low",
                description=f"{location}温度偏低({temp}°C)",
                location=location,
                severity="warning",
                raw_data=data,
            )
        return SemanticEvent(
            source_agent=agent_id,
            event_type="temperature_normal",
            description=f"{location}温度正常({temp}°C)",
            location=location,
            severity="info",
            raw_data=data,
        )

    @classmethod
    def _extract_humidity(cls, agent_id: str, data: dict) -> SemanticEvent:
        hum = float(data.get("humidity", data.get("value", 0.5)))
        location = str(data.get("location", ""))
        if hum > cls.HUMIDITY_HIGH:
            return SemanticEvent(
                source_agent=agent_id, event_type="humidity_high",
                description=f"{location}湿度过高({hum*100:.0f}%)",
                location=location, severity="warning", raw_data=data)
        elif hum < cls.HUMIDITY_LOW:
            return SemanticEvent(
                source_agent=agent_id, event_type="humidity_low",
                description=f"{location}湿度过低({hum*100:.0f}%)",
                location=location, severity="info", raw_data=data)
        return SemanticEvent(
            source_agent=agent_id, event_type="humidity_normal",
            description=f"{location}湿度正常({hum*100:.0f}%)",
            location=location, severity="info", raw_data=data)

    @classmethod
    def _extract_motion(cls, agent_id: str, data: dict) -> SemanticEvent:
        detected = bool(data.get("motion", data.get("occupancy", data.get("value", False))))
        location = str(data.get("location", ""))
        if detected:
            return SemanticEvent(
                source_agent=agent_id, event_type="person_detected",
                description=f"{location}有人进入", location=location,
                severity="info", raw_data=data)
        return SemanticEvent(
            source_agent=agent_id, event_type="person_left",
            description=f"{location}人员离开", location=location,
            severity="info", raw_data=data)

    @classmethod
    def _extract_door_window(cls, agent_id: str, sensor_type: str, data: dict) -> SemanticEvent:
        is_open = bool(data.get("open", data.get("contact", data.get("value", False))))
        location = str(data.get("location", ""))
        event_type = f"{sensor_type}_{'open' if is_open else 'closed'}"
        desc = f"{location}{'已打开' if is_open else '已关闭'}"
        return SemanticEvent(
            source_agent=agent_id, event_type=event_type,
            description=desc, location=location,
            severity="warning" if is_open else "info",
            raw_data=data)

    @classmethod
    def _extract_smoke(cls, agent_id: str, data: dict) -> SemanticEvent:
        detected = bool(data.get("smoke", data.get("value", False)))
        location = str(data.get("location", ""))
        return SemanticEvent(
            source_agent=agent_id, event_type="smoke_detected",
            description=f"{location}检测到烟雾告警",
            location=location, severity="critical",
            confidence=0.95, raw_data=data)

    @classmethod
    def _extract_water_leak(cls, agent_id: str, data: dict) -> SemanticEvent:
        detected = bool(data.get("water_leak", data.get("value", False)))
        location = str(data.get("location", ""))
        return SemanticEvent(
            source_agent=agent_id, event_type="water_leak",
            description=f"{location}检测到漏水告警",
            location=location, severity="critical",
            confidence=0.95, raw_data=data)

    @classmethod
    def _extract_light(cls, agent_id: str, data: dict) -> SemanticEvent:
        lux = float(data.get("illuminance", data.get("lux", data.get("value", 500))))
        location = str(data.get("location", ""))
        if lux > 1000:
            return SemanticEvent(
                source_agent=agent_id, event_type="light_bright",
                description=f"{location}光线过亮({lux}lx)",
                location=location, severity="info", raw_data=data)
        elif lux < 50:
            return SemanticEvent(
                source_agent=agent_id, event_type="light_dim",
                description=f"{location}光线过暗({lux}lx)",
                location=location, severity="info", raw_data=data)
        return SemanticEvent(
            source_agent=agent_id, event_type="light_normal",
            description=f"{location}光线正常({lux}lx)",
            location=location, severity="info", raw_data=data)

    @classmethod
    def _extract_energy(cls, agent_id: str, data: dict) -> SemanticEvent:
        power = float(data.get("power", data.get("value", 0)))
        limit = float(data.get("limit", 1000))
        if power > limit:
            return SemanticEvent(
                source_agent=agent_id, event_type="energy_overload",
                description=f"用电超载({power}W > {limit}W限制)",
                severity="critical", raw_data=data)
        return SemanticEvent(
            source_agent=agent_id, event_type="energy_normal",
            description=f"功率正常({power}W)",
            severity="info", raw_data=data)

    @classmethod
    def _extract_battery(cls, agent_id: str, data: dict) -> SemanticEvent:
        level = float(data.get("battery", data.get("value", 100)))
        if level < 20:
            return SemanticEvent(
                source_agent=agent_id, event_type="battery_low",
                description=f"电量不足({level:.0f}%)",
                severity="warning", raw_data=data)
        return SemanticEvent(
            source_agent=agent_id, event_type="battery_normal",
            description=f"电量正常({level:.0f}%)",
            severity="info", raw_data=data)

    @classmethod
    def _extract_generic(cls, agent_id: str, sensor_type: str, data: dict) -> SemanticEvent:
        val = data.get("value", str(data))
        return SemanticEvent(
            source_agent=agent_id, event_type=f"sensor_{sensor_type}",
            description=f"{sensor_type}传感器: {val}",
            severity="info", raw_data=data)

    @classmethod
    def extract_intent(cls, text: str, context: str = "") -> SemanticIntent:
        """从自然语言命令提取语义意图（规则版，可升级为 LLM 版）

        规则匹配示例:
          - "打开客厅灯" → {action: "turn_on", target: "living_room_light"}
          - "离家模式" → {action: "scene_activate", target: "away"}
          - "温度调高到 24 度" → {action: "set_temperature", target: "", parameters: {temperature: 24}}
        """
        text_lower = text.lower().strip()

        # 场景模式
        if "离家" in text or "离开" in text:
            return SemanticIntent(action="scene_activate", target="away",
                                 parameters={"scene": "away"}, context=context,
                                 confidence=0.9)
        if "回家" in text or "到家" in text:
            return SemanticIntent(action="scene_activate", target="home",
                                 parameters={"scene": "home"}, context=context,
                                 confidence=0.9)
        if "睡眠" in text or "睡觉" in text or "晚安" in text:
            return SemanticIntent(action="scene_activate", target="sleep",
                                 parameters={"scene": "sleep"}, context=context,
                                 confidence=0.9)

        # 灯光控制
        if "开" in text and "灯" in text:
            location = cls._extract_location(text)
            return SemanticIntent(action="turn_on", target=f"{location}_light",
                                 context=context, confidence=0.85)
        if "关" in text and "灯" in text:
            location = cls._extract_location(text)
            return SemanticIntent(action="turn_off", target=f"{location}_light",
                                 context=context, confidence=0.85)
        if "调暗" in text or "暗一点" in text:
            location = cls._extract_location(text)
            return SemanticIntent(action="dim", target=f"{location}_light",
                                 parameters={"intensity": 0.3}, context=context,
                                 confidence=0.80)

        # 温度控制
        temp = cls._extract_temperature_value(text)
        if temp is not None:
            location = cls._extract_location(text)
            return SemanticIntent(action="set_temperature",
                                 target=f"{location}_ac" if location else "ac",
                                 parameters={"temperature": temp}, context=context,
                                 confidence=0.85)

        # 安防
        if "布防" in text or "设防" in text:
            return SemanticIntent(action="arm_security", context=context, confidence=0.9)
        if "撤防" in text:
            return SemanticIntent(action="disarm_security", context=context, confidence=0.9)

        # 通用
        return SemanticIntent(action="unknown", parameters={"raw": text},
                             context=context, confidence=0.5)

    @staticmethod
    def _extract_location(text: str) -> str:
        locations = ["客厅", "卧室", "厨房", "卫生间", "阳台", "书房", "玄关", "走廊"]
        for loc in locations:
            if loc in text:
                return loc
        return ""

    @staticmethod
    def _extract_temperature_value(text: str) -> float | None:
        import re
        match = re.search(r'(\d+)\s*度', text)
        if match:
            return float(match.group(1))
        match = re.search(r'温度.*?(\d+)', text)
        if match:
            return float(match.group(1))
        return None
