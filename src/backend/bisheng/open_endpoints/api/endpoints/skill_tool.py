from typing import Optional

from fastapi import APIRouter, Body

from bisheng.api.services.tool import ToolServices
from bisheng.api.v1.schemas import resp_200
from bisheng.database.constants import ToolPresetType


router = APIRouter(prefix="/tools/skill", tags=["OpenSkillTool"])


@router.get("")
def list_skill_tools():
    return resp_200(data=ToolServices.list_public_skill_tools())


@router.post("/{tool_id}/execute")
async def execute_skill_tool(tool_id: int, request_params: dict = Body(default={})):
    return resp_200(data=await ToolServices.execute_skill_tool(tool_id, request_params))
