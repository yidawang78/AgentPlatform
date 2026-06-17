"""REST API for agent capability registration and matching."""

from fastapi import APIRouter, Depends, Query

from bisheng.common.schemas.api import UnifiedResponseModel, resp_200

from ..domain.models.agent_type import AgentCategory
from ..domain.models.capability import CapabilityVector
from ..domain.services.registry import registry

router = APIRouter(prefix="/capability", tags=["Agent Capability"])


@router.post("/register", response_model=UnifiedResponseModel)
async def register_agent(
    agent_id: str = Query(..., description="Unique agent id"),
    agent_name: str = Query(..., description="Agent display name"),
    agent_type: AgentCategory = Query(..., description="Agent category"),
    brand: str = Query("", description="Device brand"),
    model: str = Query("", description="Device model"),
    protocol: str = Query("", description="Device access protocol"),
    template_id: str = Query("", description="Device profile template id"),
    capability: CapabilityVector = Depends(),  # pyright: ignore[reportArgumentType]
):
    record = await registry.aregister(
        agent_id=agent_id,
        agent_name=agent_name,
        agent_type=agent_type,
        capability=capability,
        brand=brand,
        model=model,
        protocol=protocol,
        template_id=template_id,
    )
    return resp_200(data=record.model_dump())


@router.post("/register/batch", response_model=UnifiedResponseModel)
async def register_agents_batch(records: list[dict]):
    results = []
    for item in records:
        capability = CapabilityVector(**item.get("capability", {}))
        record = await registry.aregister(
            agent_id=item["agent_id"],
            agent_name=item["agent_name"],
            agent_type=AgentCategory(item["agent_type"]),
            capability=capability,
            brand=item.get("brand", ""),
            model=item.get("model", ""),
            protocol=item.get("protocol", ""),
            template_id=item.get("template_id", ""),
        )
        results.append(record.model_dump())
    return resp_200(data=results)


@router.post("/search", response_model=UnifiedResponseModel)
async def search_agents(target: CapabilityVector, top_k: int = 5):
    matches = await registry.asearch(target, top_k=top_k)
    return resp_200(data=[{"record": record.model_dump(), "score": score} for record, score in matches])


@router.get("/agents", response_model=UnifiedResponseModel)
async def list_agents():
    records = await registry.alist_all()
    return resp_200(data=[record.model_dump() for record in records])


@router.get("/categories", response_model=UnifiedResponseModel)
async def get_categories():
    return resp_200(data=registry.get_categories())


@router.get("/dimensions", response_model=UnifiedResponseModel)
async def get_dimensions():
    return resp_200(data=registry.get_dimensions())


@router.get("/{agent_id}", response_model=UnifiedResponseModel)
async def get_agent(agent_id: str):
    record = await registry.aget(agent_id)
    if not record:
        return resp_200(data=None)
    return resp_200(data=record.model_dump())


@router.put("/update/{agent_id}", response_model=UnifiedResponseModel)
async def update_agent(agent_id: str, capability: CapabilityVector):
    record = await registry.aupdate(agent_id, capability)
    if not record:
        return resp_200(data=None)
    return resp_200(data=record.model_dump())


@router.delete("/unregister/{agent_id}", response_model=UnifiedResponseModel)
async def unregister_agent(agent_id: str):
    deleted = await registry.aunregister(agent_id)
    return resp_200(data={"deleted": deleted})
