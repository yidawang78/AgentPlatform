"""Arbitration REST API."""

from __future__ import annotations

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from bisheng.common.schemas.api import UnifiedResponseModel, resp_200

from ..domain.models.task import ArbitratedTask
from ..domain.services.acceptance_scenario import acceptance_scenario
from ..domain.services.arbiter import ConflictArbiter
from ..domain.services.healer import SelfHealingEngine
from ..domain.services.metrics import collector
from ..domain.services.simulation_session import simulation_sessions

router = APIRouter(prefix="/arbitration", tags=["Arbitration"])

arbiter = ConflictArbiter()
healer = SelfHealingEngine(arbiter)


class ArbitrationRequest(BaseModel):
    tasks: list[ArbitratedTask] = Field(default_factory=list)
    agents: list[str] = Field(default_factory=list)


class HealRequest(BaseModel):
    faulty_agent_id: str
    tasks: list[ArbitratedTask] = Field(default_factory=list)
    available_agents: list[str] = Field(default_factory=list)


class MetricsCollectRequest(BaseModel):
    tasks: list[ArbitratedTask] = Field(default_factory=list)
    agent_count: int = Field(default=0, ge=0)


class AcceptanceSimulationRequest(BaseModel):
    tasks: list[ArbitratedTask] | None = None
    agents: list[str] | None = None


class CreateSimulationSessionRequest(BaseModel):
    scenario_name: str = Field(default="acceptance")


class MeshActionRequest(BaseModel):
    action: str = Field(..., description="discover | semantic_broadcast | offline_drill | recover_sync")
    payload: dict = Field(default_factory=dict)


class SessionArbitrationRequest(BaseModel):
    tasks: list[ArbitratedTask] | None = None
    weights: dict[str, float] | None = None
    faulty_agent_id: str = ""


@router.get("/acceptance/scenario", response_model=UnifiedResponseModel)
async def get_acceptance_scenario():
    return resp_200(data=acceptance_scenario.build_scenario())


@router.post("/acceptance/session", response_model=UnifiedResponseModel)
async def create_acceptance_session(request: CreateSimulationSessionRequest | None = None):
    payload = request or CreateSimulationSessionRequest()
    return resp_200(data=await simulation_sessions.create_session(payload.scenario_name))


@router.get("/acceptance/session/{session_id}", response_model=UnifiedResponseModel)
async def get_acceptance_session(session_id: str):
    return resp_200(data=await simulation_sessions.get_session(session_id))


@router.post("/acceptance/session/{session_id}/reset", response_model=UnifiedResponseModel)
async def reset_acceptance_session(session_id: str):
    return resp_200(data=await simulation_sessions.reset_session(session_id))


@router.post("/acceptance/session/{session_id}/matching/recalculate", response_model=UnifiedResponseModel)
async def recalculate_acceptance_session_matching(session_id: str):
    return resp_200(data=await simulation_sessions.recalculate_matching(session_id))


@router.post("/acceptance/session/{session_id}/mesh/action", response_model=UnifiedResponseModel)
async def run_acceptance_session_mesh_action(session_id: str, request: MeshActionRequest):
    return resp_200(data=await simulation_sessions.mesh_action(session_id, request.action, request.payload))


@router.post("/acceptance/session/{session_id}/arbitration/simulate", response_model=UnifiedResponseModel)
async def simulate_acceptance_session_arbitration(session_id: str, request: SessionArbitrationRequest | None = None):
    payload = request or SessionArbitrationRequest()
    return resp_200(
        data=await simulation_sessions.simulate_arbitration(
            session_id=session_id,
            weights=payload.weights,
            tasks=payload.tasks,
            faulty_agent_id=payload.faulty_agent_id,
        )
    )


@router.post("/acceptance/matching/recalculate", response_model=UnifiedResponseModel)
async def recalculate_acceptance_matching():
    return resp_200(data=acceptance_scenario.recalculate_matching())


@router.post("/acceptance/simulate", response_model=UnifiedResponseModel)
async def simulate_acceptance_scenario(request: AcceptanceSimulationRequest | None = None):
    payload = request or AcceptanceSimulationRequest()
    return resp_200(data=acceptance_scenario.simulate(tasks=payload.tasks, agent_ids=payload.agents))


@router.post("/arbitrate", response_model=UnifiedResponseModel)
async def arbitrate_tasks(request: ArbitrationRequest):
    schedule, conflicts = arbiter.arbitrate(request.tasks, request.agents)
    return resp_200(data={
        "schedule": [task.model_dump(mode="json") for task in schedule],
        "conflicts": [conflict.model_dump(mode="json") for conflict in conflicts],
        "resolved_count": len([conflict for conflict in conflicts if conflict.resolved]),
    })


@router.post("/detect", response_model=UnifiedResponseModel)
async def detect_conflicts(request: ArbitrationRequest):
    resource = arbiter.detector.detect_resource_conflicts(request.tasks, len(request.agents))
    net = arbiter.build_petri_net(request.tasks, request.agents)
    structural = arbiter.detector.detect_structural_conflicts(net)
    deadlocks = arbiter.detector.detect_deadlocks(net)
    return resp_200(data={
        "resource_conflicts": [conflict.model_dump(mode="json") for conflict in resource],
        "structural_conflicts": [conflict.model_dump(mode="json") for conflict in structural],
        "deadlocked_transitions": deadlocks,
    })


@router.post("/heal", response_model=UnifiedResponseModel)
async def self_heal(request: HealRequest):
    result = healer.heal(request.faulty_agent_id, request.tasks, request.available_agents)
    return resp_200(data={
        "tasks": [task.model_dump(mode="json") for task in result],
        "events": [event.model_dump(mode="json") for event in healer.events[-3:]],
    })


@router.post("/heartbeat", response_model=UnifiedResponseModel)
async def agent_heartbeat(agent_id: str = Query(...)):
    healer.heartbeat(agent_id)
    return resp_200(data={"agent_id": agent_id, "ok": True})


@router.post("/metrics/collect", response_model=UnifiedResponseModel)
async def collect_metrics(request: MetricsCollectRequest):
    snapshot = collector.collect(request.tasks, request.agent_count)
    return resp_200(data=snapshot.model_dump(mode="json"))


@router.get("/metrics/history", response_model=UnifiedResponseModel)
async def metrics_history():
    return resp_200(data=[snapshot.model_dump(mode="json") for snapshot in collector.history])


@router.get("/metrics/compare", response_model=UnifiedResponseModel)
async def compare_metrics():
    return resp_200(data=collector.compare())


@router.post("/petri-net", response_model=UnifiedResponseModel)
async def build_petri_net(request: ArbitrationRequest):
    net = arbiter.build_petri_net(request.tasks, request.agents)
    return resp_200(data={
        "node_count": net.node_count(),
        "elements": net.to_cytoscape(),
    })
