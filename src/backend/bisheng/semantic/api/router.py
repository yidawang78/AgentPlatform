"""语义交互 REST API"""

from fastapi import APIRouter, Query
from pydantic import BaseModel, Field

from bisheng.common.schemas.api import resp_200, UnifiedResponseModel

from ..domain.models.message import SemanticMessage, SemanticIntent
from ..domain.services.extractor import SemanticExtractor
from ..domain.services.local_engine import LocalCoordinationEngine, LocalSOP
from ..domain.services.mesh import CapabilityAdvertisement, DecentralizedMesh
from ..domain.services.router import SemanticRouter

router = APIRouter(prefix="/semantic", tags=["Semantic"])

mesh = DecentralizedMesh(agent_id="local_gateway", agent_type="gateway")
semantic_router = SemanticRouter(mesh=mesh)
local_engine = LocalCoordinationEngine(mesh=mesh, router=semantic_router)


class RouteIntentRequest(BaseModel):
    intent: SemanticIntent
    multicast: bool = False
    top_k: int = Field(default=3, ge=1, le=50)
    required_capabilities: dict[str, float] = Field(default_factory=dict)


class CoordinateIntentRequest(BaseModel):
    intent: SemanticIntent
    multicast: bool = False


@router.post("/extract/sensor", response_model=UnifiedResponseModel)
async def extract_sensor_event(
    agent_id: str = Query(...),
    sensor_type: str = Query(...),
    raw_data: dict = None,
):
    event = SemanticExtractor.extract_sensor_event(agent_id, sensor_type, raw_data or {})
    return resp_200(data=event.model_dump() if event else None)


@router.post("/extract/intent", response_model=UnifiedResponseModel)
async def extract_intent(
    text: str = Query(...),
    context: str = Query(""),
):
    intent = SemanticExtractor.extract_intent(text, context)
    return resp_200(data=intent.model_dump())


@router.post("/encode", response_model=UnifiedResponseModel)
async def encode_message(msg: SemanticMessage):
    data = msg.model_dump()
    data["estimated_size"] = msg.estimate_size()
    return resp_200(data=data)


@router.post("/decode", response_model=UnifiedResponseModel)
async def decode_message(data: dict):
    msg = SemanticMessage(**data)
    return resp_200(data=msg.model_dump())


@router.get("/events", response_model=UnifiedResponseModel)
async def list_event_types():
    from ..domain.models.message import EVENT_TYPES
    return resp_200(data=EVENT_TYPES)


@router.post("/mesh/advertise", response_model=UnifiedResponseModel)
async def advertise_capability(adv: CapabilityAdvertisement):
    accepted = mesh.receive_broadcast(adv)
    mesh.form_mesh()
    return resp_200(data={"accepted": accepted, "topology": mesh.get_topology().model_dump()})


@router.post("/mesh/local-advertise", response_model=UnifiedResponseModel)
async def local_advertise(capabilities: dict, can_be_gateway: bool = Query(False)):
    adv = mesh.broadcast_capability(capabilities, can_be_gateway=can_be_gateway)
    mesh.form_mesh()
    return resp_200(data=adv.model_dump())


@router.get("/mesh/discover", response_model=UnifiedResponseModel)
async def discover_mesh():
    discovered = mesh.discover()
    topology = mesh.form_mesh()
    return resp_200(data={"discovered": discovered, "topology": topology.model_dump()})


@router.get("/mesh/topology", response_model=UnifiedResponseModel)
async def mesh_topology():
    topology = mesh.form_mesh()
    return resp_200(data=topology.model_dump())


@router.get("/mesh/peers", response_model=UnifiedResponseModel)
async def mesh_peers(agent_type: str = Query("")):
    peers = mesh.find_by_type(agent_type) if agent_type else mesh.get_all_peers()
    return resp_200(data=peers)


@router.post("/route/intent", response_model=UnifiedResponseModel)
async def route_intent(request: RouteIntentRequest):
    decision = semantic_router.route_intent(
        request.intent,
        multicast=request.multicast,
        top_k=request.top_k,
        required_capabilities=request.required_capabilities,
    )
    return resp_200(data=decision.model_dump())


@router.post("/route/message", response_model=UnifiedResponseModel)
async def route_message(msg: SemanticMessage, multicast: bool = Query(False), top_k: int = Query(3)):
    decision = semantic_router.route_message(msg, multicast=multicast, top_k=top_k)
    return resp_200(data=decision.model_dump())


@router.post("/route/feedback", response_model=UnifiedResponseModel)
async def route_feedback(
    action: str = Query(...),
    agent_id: str = Query(...),
    success: bool = Query(...),
    latency_ms: int = Query(50),
):
    semantic_router.record_feedback(action, agent_id, success, latency_ms)
    return resp_200(data={"cache": semantic_router.cache_stats()})


@router.post("/local/heartbeat", response_model=UnifiedResponseModel)
async def local_heartbeat(upstream_ok: bool = Query(True)):
    mode = local_engine.heartbeat(upstream_ok=upstream_ok)
    return resp_200(data={"mode": mode.value})


@router.get("/local/status", response_model=UnifiedResponseModel)
async def local_status():
    return resp_200(data=local_engine.status())


@router.post("/local/sop", response_model=UnifiedResponseModel)
async def register_local_sop(sop: LocalSOP):
    return resp_200(data=local_engine.register_sop(sop).model_dump())


@router.get("/local/sop", response_model=UnifiedResponseModel)
async def list_local_sops():
    return resp_200(data=[s.model_dump() for s in local_engine.list_sops()])


@router.delete("/local/sop/{sop_id}", response_model=UnifiedResponseModel)
async def delete_local_sop(sop_id: str):
    return resp_200(data={"removed": local_engine.remove_sop(sop_id)})


@router.post("/local/coordinate", response_model=UnifiedResponseModel)
async def coordinate_locally(request: CoordinateIntentRequest):
    result = local_engine.coordinate_intent(request.intent, multicast=request.multicast)
    return resp_200(data=result.model_dump(mode="json"))


@router.post("/local/recover-sync", response_model=UnifiedResponseModel)
async def recover_and_sync():
    return resp_200(data=local_engine.recover_and_sync())
