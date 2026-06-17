"""Persistent simulation sessions for the multi-agent acceptance scenario."""

from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from typing import Any

from sqlmodel import select

from bisheng.core.database import get_async_db_session
from bisheng.database.base import uuid_hex
from bisheng.database.models.multi_agent import (
    ConflictEvent,
    MetricsRecord,
    MultiAgentSimulationEvent,
    MultiAgentSimulationSession,
    PetriNetSnapshot,
    SelfHealingEvent,
    SemanticMessageLog,
)

from ..models.task import ArbitratedTask
from .acceptance_scenario import acceptance_scenario


class SimulationSessionService:
    """Stateful orchestration facade over the deterministic acceptance scenario."""

    def __init__(self):
        self.scenario_name = "acceptance"

    async def create_session(self, scenario_name: str = "acceptance") -> dict:
        snapshot = acceptance_scenario.build_scenario()
        session_id = f"sim_{uuid_hex()[:16]}"
        row = MultiAgentSimulationSession(
            session_id=session_id,
            scenario_name=scenario_name or self.scenario_name,
            status="ready",
            network_mode="online",
            current_weights=snapshot["arbitration"]["weights"],
            current_snapshot=snapshot,
            event_seq=0,
        )
        async with get_async_db_session() as session:
            session.add(row)
            await self._append_event(
                session=session,
                row=row,
                event_type="session.created",
                payload={"scenario_name": row.scenario_name},
                result=self._summary(snapshot, row),
            )
            await self._persist_observability(session, row, "session.created")
            await session.commit()
            events = await self._load_events(session, row.session_id)
            return self._state(row, events)

    async def get_session(self, session_id: str) -> dict | None:
        async with get_async_db_session() as session:
            row = await session.get(MultiAgentSimulationSession, session_id)
            if not row:
                return None
            events = await self._load_events(session, session_id)
            return self._state(row, events)

    async def reset_session(self, session_id: str) -> dict | None:
        async with get_async_db_session() as session:
            row = await session.get(MultiAgentSimulationSession, session_id)
            if not row:
                return None
            snapshot = acceptance_scenario.build_scenario()
            row.status = "ready"
            row.network_mode = "online"
            row.current_weights = snapshot["arbitration"]["weights"]
            row.current_snapshot = snapshot
            self._touch(row)
            session.add(row)
            await self._append_event(
                session=session,
                row=row,
                event_type="session.reset",
                payload={},
                result=self._summary(snapshot, row),
            )
            await self._persist_observability(session, row, "session.reset")
            await session.commit()
            events = await self._load_events(session, session_id)
            return self._state(row, events)

    async def recalculate_matching(self, session_id: str) -> dict | None:
        async with get_async_db_session() as session:
            row = await session.get(MultiAgentSimulationSession, session_id)
            if not row:
                return None
            snapshot = deepcopy(row.current_snapshot or acceptance_scenario.build_scenario())
            recalculated = acceptance_scenario.recalculate_matching()
            snapshot["overview"].update(recalculated)
            row.current_snapshot = snapshot
            row.status = "capability_recalculated"
            self._touch(row)
            session.add(row)
            await self._append_event(
                session=session,
                row=row,
                event_type="matching.recalculate",
                payload={},
                result={
                    "coverage_rate": recalculated["standardization"]["coverage_rate"],
                    "agent_types": recalculated["standardization"]["actual_agent_types"],
                },
            )
            await self._persist_observability(session, row, "matching.recalculate")
            await session.commit()
            events = await self._load_events(session, session_id)
            return self._state(row, events)

    async def mesh_action(self, session_id: str, action: str, payload: dict[str, Any] | None = None) -> dict | None:
        async with get_async_db_session() as session:
            row = await session.get(MultiAgentSimulationSession, session_id)
            if not row:
                return None
            snapshot = deepcopy(row.current_snapshot or acceptance_scenario.build_scenario())
            action_payload = payload or {}
            result = self._apply_mesh_action(snapshot, row, action, action_payload)
            row.current_snapshot = snapshot
            self._touch(row)
            session.add(row)
            await self._append_event(
                session=session,
                row=row,
                event_type=f"mesh.{action}",
                payload=action_payload,
                result=result,
            )
            await self._persist_observability(session, row, f"mesh.{action}")
            await session.commit()
            events = await self._load_events(session, session_id)
            return self._state(row, events)

    async def simulate_arbitration(
        self,
        session_id: str,
        weights: dict[str, float] | None = None,
        tasks: list[ArbitratedTask] | None = None,
        faulty_agent_id: str = "",
    ) -> dict | None:
        async with get_async_db_session() as session:
            row = await session.get(MultiAgentSimulationSession, session_id)
            if not row:
                return None
            snapshot = deepcopy(row.current_snapshot or acceptance_scenario.build_scenario())
            agent_ids = [agent["id"] for agent in snapshot["overview"]["agents"]]
            arbitration = acceptance_scenario.simulate(tasks=tasks, agent_ids=agent_ids)
            if weights:
                arbitration["weights"] = weights
                row.current_weights = weights
            elif row.current_weights:
                arbitration["weights"] = row.current_weights
            if faulty_agent_id:
                self._apply_fault_injection(arbitration, faulty_agent_id)
            snapshot["arbitration"] = arbitration
            snapshot["acceptance"] = self._acceptance_from_snapshot(snapshot)
            row.current_snapshot = snapshot
            row.status = "self_healed" if faulty_agent_id else "arbitrated"
            self._touch(row)
            session.add(row)
            event_type = "arbitration.fault_injection" if faulty_agent_id else "arbitration.simulate"
            await self._append_event(
                session=session,
                row=row,
                event_type=event_type,
                payload={"weights": arbitration["weights"], "faulty_agent_id": faulty_agent_id},
                result={
                    "conflict_count": len(arbitration["conflicts"]),
                    "selected_task_ids": arbitration["decision"]["selected_task_ids"],
                    "improvement_rate": arbitration["efficiency"]["improvement_rate"],
                    "self_healing": arbitration.get("self_healing", {}),
                },
            )
            await self._persist_observability(session, row, event_type)
            await session.commit()
            events = await self._load_events(session, session_id)
            return self._state(row, events)

    @staticmethod
    def _touch(row: MultiAgentSimulationSession) -> None:
        row.update_time = datetime.now()

    async def _append_event(
        self,
        session,
        row: MultiAgentSimulationSession,
        event_type: str,
        payload: dict[str, Any],
        result: dict[str, Any],
    ) -> MultiAgentSimulationEvent:
        row.event_seq += 1
        event = MultiAgentSimulationEvent(
            session_id=row.session_id,
            event_seq=row.event_seq,
            event_type=event_type,
            payload=payload,
            result=result,
        )
        session.add(event)
        return event

    async def _load_events(self, session, session_id: str) -> list[MultiAgentSimulationEvent]:
        statement = (
            select(MultiAgentSimulationEvent)
            .where(MultiAgentSimulationEvent.session_id == session_id)
            .order_by(MultiAgentSimulationEvent.event_seq)
        )
        return (await session.exec(statement)).all()

    def _state(self, row: MultiAgentSimulationSession, events: list[MultiAgentSimulationEvent]) -> dict:
        snapshot = row.current_snapshot or {}
        return {
            "session": {
                "session_id": row.session_id,
                "scenario_name": row.scenario_name,
                "status": row.status,
                "network_mode": row.network_mode,
                "event_seq": row.event_seq,
                "created_at": self._datetime(row.create_time),
                "updated_at": self._datetime(row.update_time),
            },
            "scenario": snapshot,
            "summary": self._summary(snapshot, row),
            "events": [self._event_dict(event) for event in events[-50:]],
        }

    @staticmethod
    def _event_dict(event: MultiAgentSimulationEvent) -> dict:
        return {
            "event_id": event.event_id,
            "session_id": event.session_id,
            "event_seq": event.event_seq,
            "event_type": event.event_type,
            "payload": event.payload,
            "result": event.result,
            "created_at": SimulationSessionService._datetime(event.create_time),
        }

    @staticmethod
    def _datetime(value: datetime | None) -> str:
        return value.isoformat() if value else ""

    @staticmethod
    def _summary(snapshot: dict, row: MultiAgentSimulationSession) -> dict:
        overview = snapshot.get("overview", {})
        semantic = snapshot.get("semantic_network", {})
        arbitration = snapshot.get("arbitration", {})
        standardization = overview.get("standardization", {})
        communication = semantic.get("communication", {})
        efficiency = arbitration.get("efficiency", {})
        return {
            "session_id": row.session_id,
            "network_mode": row.network_mode,
            "status": row.status,
            "agent_count": len(overview.get("agents", [])),
            "agent_type_count": standardization.get("actual_agent_types", 0),
            "required_agent_types": standardization.get("required_agent_types", 10),
            "coverage_rate": standardization.get("coverage_rate", 0),
            "communication_reduction_rate": communication.get("reduction_rate", 0),
            "communication_meets_target": communication.get("reduction_rate", 0) >= 30,
            "efficiency_improvement_rate": efficiency.get("improvement_rate", 0),
            "efficiency_meets_target": efficiency.get("improvement_rate", 0) >= 10,
            "pending_sync_count": semantic.get("local_survival", {}).get("pending_sync_count", 0),
        }

    @staticmethod
    def _apply_mesh_action(
        snapshot: dict,
        row: MultiAgentSimulationSession,
        action: str,
        payload: dict[str, Any],
    ) -> dict:
        semantic = snapshot.setdefault("semantic_network", {})
        local_survival = semantic.setdefault("local_survival", {})
        logs = semantic.setdefault("logs", [])
        nodes = semantic.setdefault("nodes", [])

        if action == "discover":
            row.network_mode = "online"
            for node in nodes:
                if node.get("status") in {"离线", "offline", "offline_survival", "离线存活"}:
                    node["status"] = "在线"
            local_survival["pending_sync_count"] = 0
            result = {"discovered_nodes": len(nodes), "network_mode": row.network_mode}
        elif action == "semantic_broadcast":
            row.network_mode = "online"
            logs.append(
                SimulationSessionService._semantic_log(
                    log_id=f"m{len(logs) + 1}",
                    source=payload.get("source", "gateway-01"),
                    target=payload.get("target", "light-01"),
                    intent=payload.get("intent", "场景激活"),
                    raw_bytes=payload.get("raw_bytes", 360),
                    semantic_bytes=payload.get("semantic_bytes", 76),
                    latency_ms=payload.get("latency_ms", 10),
                    result="完成",
                )
            )
            result = {"broadcast_count": 1, "network_mode": row.network_mode}
        elif action == "offline_drill":
            row.network_mode = "offline"
            for node in nodes:
                node["status"] = "离线存活" if node.get("id") != "tv-01" else "离线"
            local_survival["pending_sync_count"] = max(3, local_survival.get("pending_sync_count", 0))
            local_survival["description"] = "外网断开后，本地 SOP 接管安防、健康、照明与能耗任务，结果进入恢复同步队列。"
            logs.append(
                SimulationSessionService._semantic_log(
                    log_id=f"m{len(logs) + 1}",
                    source="door-lock-01",
                    target="health-01",
                    intent="离线安防联动",
                    raw_bytes=520,
                    semantic_bytes=88,
                    latency_ms=7,
                    result="本地执行/待同步",
                )
            )
            result = {
                "network_mode": row.network_mode,
                "survivable_agents": local_survival.get("survivable_agents", 0),
                "pending_sync_count": local_survival["pending_sync_count"],
            }
        elif action == "recover_sync":
            row.network_mode = "online"
            for node in nodes:
                node["status"] = "在线"
            synced = local_survival.get("pending_sync_count", 0)
            local_survival["pending_sync_count"] = 0
            logs.append(
                SimulationSessionService._semantic_log(
                    log_id=f"m{len(logs) + 1}",
                    source="gateway-01",
                    target="cloud",
                    intent="恢复同步",
                    raw_bytes=420,
                    semantic_bytes=90,
                    latency_ms=18,
                    result=f"已同步 {synced} 条",
                )
            )
            result = {"network_mode": row.network_mode, "synced_count": synced, "pending_sync_count": 0}
        else:
            result = {"network_mode": row.network_mode, "ignored": True, "reason": "unknown_action"}

        SimulationSessionService._recompute_communication(semantic)
        return result

    @staticmethod
    def _semantic_log(
        log_id: str,
        source: str,
        target: str,
        intent: str,
        raw_bytes: int,
        semantic_bytes: int,
        latency_ms: int,
        result: str,
    ) -> dict:
        return {
            "id": log_id,
            "time": datetime.now().strftime("%H:%M:%S"),
            "source": source,
            "target": target,
            "intent": intent,
            "result": result,
            "raw_bytes": raw_bytes,
            "semantic_bytes": semantic_bytes,
            "latency_ms": latency_ms,
        }

    @staticmethod
    def _recompute_communication(semantic: dict) -> None:
        logs = semantic.get("logs", [])
        raw_bytes = sum(int(log.get("raw_bytes", 0)) for log in logs)
        semantic_bytes = sum(int(log.get("semantic_bytes", 0)) for log in logs)
        reduction = round((1 - semantic_bytes / raw_bytes) * 100, 1) if raw_bytes else 0
        semantic["communication"] = {
            "raw_bytes": raw_bytes,
            "semantic_bytes": semantic_bytes,
            "reduction_rate": reduction,
            "meets_target": reduction >= 30,
        }

    @staticmethod
    def _apply_fault_injection(arbitration: dict, faulty_agent_id: str) -> None:
        affected = []
        for task in arbitration.get("tasks", []):
            if task.get("resource") == faulty_agent_id or faulty_agent_id in task.get("required_agents", []):
                affected.append(task.get("id"))
                if task.get("id") not in arbitration["decision"]["selected_task_ids"]:
                    task["status"] = "降级执行"
        arbitration["self_healing"] = {
            "faulty_agent_id": faulty_agent_id,
            "affected_tasks": affected,
            "strategy": "checkpoint_migration",
            "success": True,
            "latency_ms": 180,
            "result": f"{faulty_agent_id} 故障后，受影响任务已迁移或降级执行。",
        }

    @staticmethod
    def _acceptance_from_snapshot(snapshot: dict) -> dict:
        agents = snapshot.get("overview", {}).get("agents", [])
        arbitration = snapshot.get("arbitration", {})
        conflicts = arbitration.get("conflicts", [])
        efficiency = arbitration.get("efficiency", {})
        return {
            "agent_count": len(agents),
            "task_count": len(arbitration.get("tasks", [])),
            "conflict_count": len(conflicts),
            "all_conflicts_resolved": all(conflict.get("resolved") for conflict in conflicts),
            "ab_improvement_rate": efficiency.get("improvement_rate", 0),
            "meets_10_percent_target": efficiency.get("improvement_rate", 0) >= 10,
        }

    async def _persist_observability(self, session, row: MultiAgentSimulationSession, event_type: str) -> None:
        snapshot = row.current_snapshot or {}
        arbitration = snapshot.get("arbitration", {})
        semantic = snapshot.get("semantic_network", {})
        overview = snapshot.get("overview", {})
        petri = arbitration.get("petri_net", {})
        elements = petri.get("elements", [])
        places = {item["data"]["id"]: item["data"] for item in elements if item.get("data", {}).get("type") == "place"}
        transitions = {
            item["data"]["id"]: item["data"]
            for item in elements
            if item.get("data", {}).get("type") == "transition"
        }
        arcs = [
            item["data"]
            for item in elements
            if item.get("data", {}).get("type") in {"pt", "tp"}
        ]
        session.add(
            PetriNetSnapshot(
                name=event_type,
                scenario_id=row.session_id,
                places=places,
                transitions=transitions,
                arcs=arcs,
                marking={key: value.get("tokens", 0) for key, value in places.items()},
                cytoscape=elements,
                node_count=int(petri.get("node_count") or len(places) + len(transitions)),
                conflict_count=len(arbitration.get("conflicts", [])),
                status=row.status,
            )
        )
        metrics = [
            ("coverage_rate", "capability", overview.get("standardization", {}).get("coverage_rate", 0), "%"),
            ("communication_reduction_rate", "semantic", semantic.get("communication", {}).get("reduction_rate", 0), "%"),
            ("efficiency_improvement_rate", "arbitration", arbitration.get("efficiency", {}).get("improvement_rate", 0), "%"),
        ]
        for name, category, value, unit in metrics:
            session.add(
                MetricsRecord(
                    metric_name=name,
                    metric_category=category,
                    value=float(value or 0),
                    unit=unit,
                    labels={"event_type": event_type},
                    dimensions={"network_mode": row.network_mode, "status": row.status},
                    experiment_group="multi_agent_simulation",
                    scenario_id=row.session_id,
                )
            )
        for conflict in arbitration.get("conflicts", []):
            session.add(
                ConflictEvent(
                    conflict_id=uuid_hex(),
                    conflict_type=conflict.get("conflict_type") or conflict.get("type") or "unknown",
                    task_ids=conflict.get("task_ids", []),
                    agents_involved=conflict.get("agents_involved", []),
                    description=conflict.get("description", ""),
                    severity="high" if "安防" in conflict.get("description", "") else "medium",
                    resolved=bool(conflict.get("resolved")),
                    resolution_strategy=conflict.get("resolution_strategy", ""),
                    resolution_detail=conflict,
                )
            )
        for log in semantic.get("logs", [])[-3:]:
            session.add(
                SemanticMessageLog(
                    msg_id=f"{row.session_id}_{row.event_seq}_{log.get('id', uuid_hex()[:6])}"[:64],
                    source_agent=log.get("source", ""),
                    target_agent=log.get("target", ""),
                    intent=log.get("intent", ""),
                    action=event_type,
                    priority="high" if row.network_mode == "offline" else "medium",
                    message=log,
                    context={"network_mode": row.network_mode},
                    payload_size=int(log.get("semantic_bytes", 0)),
                    compression_ratio=semantic.get("communication", {}).get("reduction_rate", 0),
                    status=log.get("result", ""),
                )
            )
        healing = arbitration.get("self_healing")
        if healing:
            session.add(
                SelfHealingEvent(
                    fault_type="agent_fault",
                    agent_id=healing.get("faulty_agent_id", ""),
                    affected_tasks=healing.get("affected_tasks", []),
                    phase="resolved",
                    action=healing.get("strategy", ""),
                    checkpoint=healing,
                    result=healing.get("result", ""),
                    success=bool(healing.get("success")),
                    latency_ms=int(healing.get("latency_ms", 0)),
                )
            )


simulation_sessions = SimulationSessionService()
