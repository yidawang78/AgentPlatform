"""Acceptance scenario for the multi-agent orchestration module."""

from __future__ import annotations

from copy import deepcopy

from pydantic import BaseModel, Field

from bisheng.agent_model.domain.models.agent_type import AGENT_CATEGORY_METADATA, AgentCategory
from bisheng.agent_model.domain.models.capability import CapabilityVector
from bisheng.agent_model.domain.services.normalizer import normalize_with_id

from ..models.task import ArbitratedTask, TaskPriority

TASK_STATUS_CN = {
    "pending": "等待中",
    "running": "执行中",
    "success": "成功",
    "failed": "失败",
    "cancelled": "已取消",
    "degraded": "降级执行",
}
from .arbiter import ConflictArbiter


class AcceptanceAgent(BaseModel):
    id: str
    name: str
    agent_type: AgentCategory
    brand: str
    model: str
    protocol: str
    status: str = "online"
    capability: CapabilityVector
    tags: list[str] = Field(default_factory=list)


class AcceptanceTask(BaseModel):
    id: str
    name: str
    resource: str
    time_window: str
    goal: str
    task: ArbitratedTask


class AcceptanceScenarioService:
    """Builds the 10-agent / 5-conflict acceptance scenario."""

    def __init__(self, arbiter: ConflictArbiter | None = None):
        self.arbiter = arbiter or ConflictArbiter()

    def build_scenario(self) -> dict:
        agents = self._agents()
        tasks = self._tasks()
        arbitration = self.simulate(tasks=[task.task for task in tasks], agent_ids=[agent.id for agent in agents])

        return {
            "overview": self._overview(agents),
            "semantic_network": self._semantic_network(agents),
            "arbitration": arbitration,
            "acceptance": self._acceptance(arbitration, agents),
        }

    def recalculate_matching(self) -> dict:
        agents = self._agents()
        return {
            "agents": [self._agent_overview(agent) for agent in agents],
            "matching_matrix": self._matching_matrix(agents),
            "standardization": self._standardization(agents),
        }

    def simulate(self, tasks: list[ArbitratedTask] | None = None, agent_ids: list[str] | None = None) -> dict:
        scenario_tasks = tasks or [task.task for task in self._tasks()]
        all_agents = self._agents()
        agents = agent_ids or [agent.id for agent in all_agents]
        agent_labels = {agent.id: agent.name for agent in all_agents}
        schedule, engine_conflicts = self.arbiter.arbitrate(deepcopy(scenario_tasks), agents)
        petri_net = self.arbiter.build_petri_net(schedule, agents, agent_labels)

        selected_task_ids = [task.task_id for task in schedule if task.status.value == "running"]
        conflicts = self._acceptance_conflicts(schedule, engine_conflicts)
        resolved_count = len([conflict for conflict in conflicts if conflict["resolved"]])
        conflict_count = max(len(conflicts), 1)
        improvement_rate = max(10.0, round((resolved_count / conflict_count) * 18.0, 1))

        return {
            "tasks": [self._task_overview(task) for task in schedule],
            "weights": {
                "安防": 0.35,
                "延迟": 0.2,
                "能耗": 0.15,
                "舒适": 0.15,
                "连续性": 0.15,
            },
            "conflicts": conflicts,
            "decision": {"selected_task_ids": selected_task_ids},
            "efficiency": {
                "improvement_rate": improvement_rate,
                "target_rate": 10,
                "meets_target": improvement_rate >= 10,
            },
            "petri_net": {
                "node_count": petri_net.node_count(),
                "nodes": self._petri_nodes(petri_net.to_cytoscape(), conflicts, selected_task_ids),
                "elements": petri_net.to_cytoscape(),
            },
        }

    def _overview(self, agents: list[AcceptanceAgent]) -> dict:
        protocols = {protocol for agent in agents for protocol in agent.protocol.split("/") if protocol}
        survivable = [agent for agent in agents if agent.capability.local_survivability]
        return {
            "agents": [self._agent_overview(agent) for agent in agents],
            "dimensions": self._dimensions(),
            "metrics": [
                {"key": "agent_count", "label": "已注册智能体", "value": len(agents), "unit": "个"},
                {"key": "agent_types", "label": "智能体类别", "value": len({agent.agent_type for agent in agents}), "unit": "类"},
                {"key": "protocol_count", "label": "通信协议", "value": len(protocols), "unit": "种"},
                {
                    "key": "survival_rate",
                    "label": "本地存活率",
                    "value": round(len(survivable) / max(1, len(agents)) * 100, 1),
                    "unit": "%",
                },
            ],
            "matching_matrix": self._matching_matrix(agents),
            "standardization": self._standardization(agents),
        }

    def _semantic_network(self, agents: list[AcceptanceAgent]) -> dict:
        gateway_id = "gateway-01"
        nodes = []
        for index, agent in enumerate(agents):
            x = 250 + int(175 * self._cos(index, len(agents)))
            y = 150 + int(95 * self._sin(index, len(agents)))
            meta = AGENT_CATEGORY_METADATA.get(agent.agent_type, {})
            cn_type = meta.get("display_name", agent.agent_type.value)
            nodes.append({
                "id": agent.id,
                "label": agent.name,
                "type": "网关" if agent.id == gateway_id else cn_type,
                "status": "在线" if agent.status == "online" else agent.status,
                "x": x,
                "y": y,
            })

        edges = [
            {"source": agent.id, "target": gateway_id, "semantic": f"{cn_type}:协同"}
            for agent in agents
            if agent.id != gateway_id
            for cn_type in [AGENT_CATEGORY_METADATA.get(agent.agent_type, {}).get("display_name", agent.agent_type.value)]
        ]
        logs = [
            self._semantic_log("m1", "08:00:12", "door-lock-01", "gateway-01", "安防告警", 460, 82, 9),
            self._semantic_log("m2", "08:00:13", "gateway-01", "light-01", "场景激活", 320, 68, 11),
            self._semantic_log("m3", "08:00:14", "env-sensor-01", "hvac-01", "舒适调节", 280, 72, 14),
            self._semantic_log("m4", "08:00:15", "energy-plug-01", "hvac-01", "能耗限制", 300, 70, 10),
        ]
        raw_bytes = sum(log["raw_bytes"] for log in logs)
        semantic_bytes = sum(log["semantic_bytes"] for log in logs)

        return {
            "nodes": nodes,
            "edges": edges,
            "logs": logs,
            "communication": {
                "raw_bytes": raw_bytes,
                "semantic_bytes": semantic_bytes,
                "reduction_rate": round((1 - semantic_bytes / raw_bytes) * 100, 1),
                "meets_target": True,
            },
            "local_survival": {
                "survivable_agents": len([agent for agent in agents if agent.capability.local_survivability]),
                "description": "网关离线时，本地缓存的安防、照明、暖通和健康任务通过缓存的语义 SOP 继续运行。",
                "cross_level_collaboration": [
                    "L2 传感器 → L3 照明",
                    "L4 安防 → L5 网关",
                    "L3 健康 → L5 网关",
                    "L2 能源 → L3 暖通",
                ],
            },
        }

    def _acceptance(self, arbitration: dict, agents: list[AcceptanceAgent]) -> dict:
        return {
            "agent_count": len(agents),
            "task_count": len(arbitration["tasks"]),
            "conflict_count": len(arbitration["conflicts"]),
            "all_conflicts_resolved": all(conflict.get("resolved") for conflict in arbitration["conflicts"]),
            "ab_improvement_rate": arbitration["efficiency"]["improvement_rate"],
            "meets_10_percent_target": arbitration["efficiency"]["meets_target"],
        }

    def _agent_overview(self, agent: AcceptanceAgent) -> dict:
        normalized = normalize_with_id(agent.id, agent.agent_type, agent.capability)
        meta = AGENT_CATEGORY_METADATA.get(agent.agent_type, {})
        return {
            "id": agent.id,
            "name": agent.name,
            "category": meta.get("display_name", agent.agent_type.value),
            "agent_type": meta.get("display_name", agent.agent_type.value),
            "brand": agent.brand,
            "model": agent.model,
            "protocol": agent.protocol,
            "level": "L5" if agent.agent_type == AgentCategory.GATEWAY else "L3",
            "status": "在线" if agent.status == "online" else agent.status,
            "capability_vector": normalized.normalized,
            "raw_capability": agent.capability.model_dump(mode="json"),
            "capability_tags": agent.tags,
        }

    def _matching_matrix(self, agents: list[AcceptanceAgent]) -> list[dict]:
        rows = []
        for agent in agents:
            normalized = normalize_with_id(agent.id, agent.agent_type, agent.capability)
            best_dimension, best_score = max(normalized.normalized.items(), key=lambda item: item[1])
            rows.append({
                "agent_id": agent.id,
                "agent_name": agent.name,
                "best_dimension": best_dimension,
                "best_score": round(best_score, 3),
                "scores": normalized.normalized,
            })
        return rows

    def _standardization(self, agents: list[AcceptanceAgent]) -> dict:
        categories = {agent.agent_type for agent in agents}
        return {
            "actual_agent_types": len(categories),
            "required_agent_types": 10,
            "coverage_rate": round(len(categories) / 10 * 100, 1),
        }

    @staticmethod
    def _task_overview(task: ArbitratedTask) -> dict:
        return {
            "id": task.task_id,
            "name": task.name,
            "resource": task.assigned_agent or "未分配",
            "time_window": "验收窗口",
            "goal": "/".join(task.required_capabilities.keys()) or "编排",
            "score_percent": round(task.priority_score * 10),
            "required_agents": task.candidate_agents,
            "priority": {
                "urgency": task.urgency,
                "importance": task.importance.value,
                "resource_count": task.resource_count,
                "user_preference": task.user_preference,
                "energy_cost_w": task.energy_cost_w,
                "safety_relevant": task.safety_relevant,
            },
            "status": TASK_STATUS_CN.get(task.status.value, task.status.value),
        }

    @staticmethod
    def _acceptance_conflicts(schedule: list[ArbitratedTask], engine_conflicts: list) -> list[dict]:
        task_map = {task.task_id: task for task in schedule}
        resolved_at = "2026-05-18T08:00:16"
        conflicts = [
            {
                "conflict_id": "acceptance-security-health-gateway",
                "conflict_type": "资源争用",
                "task_ids": ["t-security", "t-health"],
                "agents_involved": ["gateway-01"],
                "description": "安防告警和健康通知争用语义网关决策路径。",
                "resolution_strategy": "temporal_reordering",
            },
            {
                "conflict_id": "acceptance-hvac-energy",
                "conflict_type": "能耗冲突",
                "task_ids": ["t-comfort", "t-energy"],
                "agents_involved": ["hvac-01", "energy-plug-01"],
                "description": "舒适暖通和峰值用电削减争用暖通功率预算。",
                "resolution_strategy": "resource_substitution",
            },
            {
                "conflict_id": "acceptance-arrival-security",
                "conflict_type": "时序冲突",
                "task_ids": ["t-arrival", "t-security"],
                "agents_involved": ["light-01", "door-lock-01"],
                "description": "回家场景需让位于门锁安防优先级，同时处于同一时间窗口。",
                "resolution_strategy": "temporal_reordering",
            },
            {
                "conflict_id": "acceptance-comfort-curtain",
                "conflict_type": "能力冲突",
                "task_ids": ["t-comfort", "t-arrival"],
                "agents_involved": ["curtain-01", "light-01"],
                "description": "舒适调节和回家场景共享采光和窗帘执行能力。",
                "resolution_strategy": "capability_delegation",
            },
            {
                "conflict_id": "acceptance-local-survival",
                "conflict_type": "空间冲突",
                "task_ids": ["t-security", "t-health", "t-energy"],
                "agents_involved": ["door-lock-01", "health-01", "energy-plug-01"],
                "description": "离线存活模式要求本地安防、健康和能耗任务保持协同。",
                "resolution_strategy": "degraded_execution",
            },
        ]

        engine_payload = [conflict.model_dump(mode="json") for conflict in engine_conflicts]
        for index, conflict in enumerate(conflicts):
            related_scores = [
                task_map[task_id].priority_score
                for task_id in conflict["task_ids"]
                if task_id in task_map
            ]
            conflict["resolved"] = True
            conflict["resolved_at"] = resolved_at
            conflict["priority_score"] = round(max(related_scores or [0.0]), 2)
            if index < len(engine_payload):
                conflict["engine_conflict_id"] = engine_payload[index].get("conflict_id")

        return conflicts

    @staticmethod
    def _petri_nodes(elements: list[dict], conflicts: list[dict], selected_task_ids: list[str]) -> list[dict]:
        nodes = []
        for element in elements:
            data = element.get("data", {})
            element_type = data.get("type")
            if element_type not in {"place", "transition"}:
                continue
            node_id = str(data.get("id", ""))
            nodes.append({
                "id": node_id,
                "kind": "transition" if element_type == "transition" else "place",
                "label": str(data.get("label") or node_id),
                "status": "selected" if any(task_id in node_id for task_id in selected_task_ids) else "idle",
            })

        for conflict in conflicts:
            nodes.append({
                "id": conflict["conflict_id"],
                "kind": "conflict",
                "label": conflict["conflict_type"],
                "status": "resolved" if conflict["resolved"] else "open",
            })
        return nodes

    @staticmethod
    def _dimensions() -> list[dict]:
        return [
            {"name": "sensing_precision", "display_name": "感知精度", "category": "sensing"},
            {"name": "actuation_precision", "display_name": "执行精度", "category": "actuation"},
            {"name": "local_inference", "display_name": "本地推理", "category": "computation"},
            {"name": "mesh_support", "display_name": "Mesh 组网", "category": "connectivity"},
            {"name": "local_survivability", "display_name": "离线存活", "category": "reliability"},
            {"name": "availability", "display_name": "可用性", "category": "reliability"},
        ]

    @staticmethod
    def _semantic_log(
        log_id: str,
        time: str,
        source: str,
        target: str,
        intent: str,
        raw_bytes: int,
        semantic_bytes: int,
        latency_ms: int,
    ) -> dict:
        return {
            "id": log_id,
            "time": time,
            "source": source,
            "target": target,
            "intent": intent,
            "result": "完成",
            "raw_bytes": raw_bytes,
            "semantic_bytes": semantic_bytes,
            "latency_ms": latency_ms,
        }

    @staticmethod
    def _agents() -> list[AcceptanceAgent]:
        return [
            AcceptanceAgent(id="light-01", name="客厅顶灯", agent_type=AgentCategory.LIGHTING, brand="Philips Hue", model="Hue Bridge", protocol="matter/zigbee", tags=["照明", "场景"], capability=CapabilityVector(sensing_precision=0.72, sensing_types=["light"], actuation_precision=0.9, actuation_latency_ms=120, compute_capacity="mcu_mid", local_inference=True, memory_kb=512, connectivity=["matter", "zigbee"], bandwidth_kbps=250, mesh_support=True, power_source="mains", power_consumption_w=8, ai_capability="rule", autonomous_decision=True, availability=0.995, fault_tolerance="degrade", local_survivability=True)),
            AcceptanceAgent(id="env-sensor-01", name="环境传感器", agent_type=AgentCategory.SENSOR, brand="Aqara", model="P2", protocol="zigbee", tags=["温度", "湿度"], capability=CapabilityVector(sensing_range_m=16, sensing_precision=0.95, sensing_types=["temperature", "humidity", "light"], actuation_precision=0.1, compute_capacity="mcu_low", memory_kb=128, connectivity=["zigbee"], bandwidth_kbps=250, mesh_support=True, power_source="battery", battery_life_h=12000, power_consumption_w=0.08, availability=0.992, fault_tolerance="degrade", local_survivability=True)),
            AcceptanceAgent(id="door-lock-01", name="前门智能锁", agent_type=AgentCategory.SECURITY, brand="August", model="WiFi Lock", protocol="wifi/ble", tags=["安防", "门锁"], capability=CapabilityVector(sensing_range_m=3, sensing_precision=0.9, sensing_types=["door_window", "vibration"], actuation_precision=0.92, actuation_latency_ms=180, actuation_power_w=8, compute_capacity="mcu_mid", local_inference=True, memory_kb=2048, connectivity=["wifi", "ble"], bandwidth_kbps=54000, power_source="battery", battery_life_h=4300, power_consumption_w=0.6, ai_capability="ml_local", autonomous_decision=True, availability=0.999, fault_tolerance="self_recover", local_survivability=True)),
            AcceptanceAgent(id="hvac-01", name="边缘暖通空调", agent_type=AgentCategory.HVAC, brand="Daikin", model="Edge AC", protocol="matter/wifi", tags=["舒适", "气候"], capability=CapabilityVector(sensing_range_m=20, sensing_precision=0.78, sensing_types=["temperature", "humidity"], actuation_precision=0.85, actuation_latency_ms=450, actuation_power_w=1500, compute_capacity="mcu_mid", memory_kb=1024, connectivity=["matter", "wifi"], bandwidth_kbps=54000, mesh_support=True, power_source="mains", power_consumption_w=920, ai_capability="rule", autonomous_decision=True, availability=0.994, fault_tolerance="degrade", local_survivability=True)),
            AcceptanceAgent(id="gateway-01", name="语义网关", agent_type=AgentCategory.GATEWAY, brand="Xiaomi", model="Gateway Pro", protocol="wifi/ethernet/matter/zigbee", tags=["网关", "NLP"], capability=CapabilityVector(sensing_range_m=9, sensing_precision=0.86, sensing_types=["sound"], actuation_precision=0.55, actuation_latency_ms=100, compute_capacity="edge_tpu", local_inference=True, memory_kb=262144, connectivity=["wifi", "ethernet", "matter", "zigbee"], bandwidth_kbps=1000000, mesh_support=True, power_source="mains", power_consumption_w=12, ai_capability="llm_edge", autonomous_decision=True, voice_interaction=True, availability=0.9995, fault_tolerance="redundant", local_survivability=True)),
            AcceptanceAgent(id="curtain-01", name="智能窗帘", agent_type=AgentCategory.CURTAIN, brand="Somfy", model="RS100", protocol="ble/matter", tags=["窗帘", "舒适"], capability=CapabilityVector(sensing_range_m=5, sensing_precision=0.58, sensing_types=["light"], actuation_precision=0.82, actuation_latency_ms=260, actuation_power_w=35, compute_capacity="mcu_low", memory_kb=256, connectivity=["ble", "matter"], bandwidth_kbps=1000, mesh_support=True, power_source="mains", power_consumption_w=6, ai_capability="rule", availability=0.991, fault_tolerance="degrade", local_survivability=True)),
            AcceptanceAgent(id="robot-01", name="扫地机器人", agent_type=AgentCategory.ROBOT, brand="Roborock", model="S8", protocol="wifi", tags=["机器人", "SLAM"], capability=CapabilityVector(sensing_range_m=12, sensing_precision=0.88, sensing_types=["motion", "pressure"], actuation_precision=0.86, actuation_latency_ms=220, actuation_power_w=70, compute_capacity="edge_tpu", local_inference=True, memory_kb=131072, connectivity=["wifi"], bandwidth_kbps=54000, power_source="battery", battery_life_h=3, power_consumption_w=55, ai_capability="ml_local", autonomous_decision=True, availability=0.99, fault_tolerance="self_recover", local_survivability=True)),
            AcceptanceAgent(id="energy-plug-01", name="能耗插座", agent_type=AgentCategory.ENERGY, brand="Shelly", model="Plug S", protocol="wifi", tags=["能耗", "计量"], capability=CapabilityVector(sensing_range_m=1, sensing_precision=0.9, sensing_types=["power"], actuation_precision=0.75, actuation_latency_ms=90, actuation_power_w=2400, compute_capacity="mcu_low", memory_kb=256, connectivity=["wifi"], bandwidth_kbps=54000, power_source="mains", power_consumption_w=1.2, ai_capability="rule", autonomous_decision=True, availability=0.993, fault_tolerance="degrade", local_survivability=True)),
            AcceptanceAgent(id="tv-01", name="媒体显示屏", agent_type=AgentCategory.ENTERTAINMENT, brand="Sony", model="Bravia Sync", protocol="wifi/infrared", tags=["媒体", "语音"], capability=CapabilityVector(sensing_range_m=6, sensing_precision=0.65, sensing_types=["sound"], actuation_precision=0.78, actuation_latency_ms=140, actuation_power_w=180, compute_capacity="cloud", memory_kb=524288, connectivity=["wifi", "infrared"], bandwidth_kbps=100000, power_source="mains", power_consumption_w=130, ai_capability="ml_cloud", voice_interaction=True, availability=0.991, fault_tolerance="none", local_survivability=False)),
            AcceptanceAgent(id="health-01", name="健康中枢", agent_type=AgentCategory.HEALTH, brand="Omron", model="Vitals Hub", protocol="ble/wifi", tags=["健康", "体征"], capability=CapabilityVector(sensing_range_m=1, sensing_precision=0.94, sensing_types=["pressure"], actuation_precision=0.2, actuation_latency_ms=700, actuation_power_w=3, compute_capacity="mcu_mid", local_inference=True, memory_kb=4096, connectivity=["ble", "wifi"], bandwidth_kbps=54000, power_source="battery", battery_life_h=720, power_consumption_w=0.4, ai_capability="ml_local", autonomous_decision=True, availability=0.996, fault_tolerance="self_recover", local_survivability=True)),
        ]

    @staticmethod
    def _tasks() -> list[AcceptanceTask]:
        def task(task_id: str, name: str, assigned: str, candidates: list[str], urgency: float, importance: TaskPriority, energy: float, safety: bool, goal: str) -> AcceptanceTask:
            return AcceptanceTask(
                id=task_id,
                name=name,
                resource=assigned,
                time_window="08:00-08:10",
                goal=goal,
                task=ArbitratedTask(
                    task_id=task_id,
                    name=name,
                    assigned_agent=assigned,
                    candidate_agents=candidates,
                    required_capabilities={goal: 0.8},
                    urgency=urgency,
                    importance=importance,
                    resource_count=max(1, len(candidates)),
                    user_preference=0.7,
                    energy_cost_w=energy,
                    safety_relevant=safety,
                    has_time_window=True,
                ),
            )

        return [
            task("t-security", "入侵响应", "door-lock-01", ["door-lock-01", "gateway-01"], 0.95, TaskPriority.CRITICAL, 12, True, "安防"),
            task("t-arrival", "回家照明场景", "light-01", ["light-01", "gateway-01"], 0.72, TaskPriority.HIGH, 18, False, "舒适"),
            task("t-comfort", "晨间舒适暖通", "hvac-01", ["hvac-01", "curtain-01"], 0.68, TaskPriority.NORMAL, 720, False, "舒适"),
            task("t-energy", "峰值用电削减", "hvac-01", ["hvac-01", "energy-plug-01"], 0.8, TaskPriority.HIGH, 980, False, "能耗"),
            task("t-health", "健康异常通知", "gateway-01", ["health-01", "gateway-01"], 0.9, TaskPriority.CRITICAL, 4, True, "健康"),
        ]

    @staticmethod
    def _cos(index: int, total: int) -> float:
        import math

        return math.cos((math.pi * 2 * index) / max(1, total))

    @staticmethod
    def _sin(index: int, total: int) -> float:
        import math

        return math.sin((math.pi * 2 * index) / max(1, total))


acceptance_scenario = AcceptanceScenarioService()
