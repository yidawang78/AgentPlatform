from typing import Optional

from fastapi import APIRouter, Body, Depends, Request

from bisheng.api.services.tool import ToolServices
from bisheng.api.services.user_service import UserPayload, get_login_user
from bisheng.api.v1.schemas import resp_200
from bisheng.database.constants import ToolPresetType


router = APIRouter(prefix="/tools/skill", tags=["SkillTool"])


@router.get("")
async def list_skill_tools(login_user: UserPayload = Depends(get_login_user)):
    data = await ToolServices(login_user=login_user).get_manage_tools(ToolPresetType.SKILL)
    return resp_200(data=data)


@router.get("/sources")
def list_skill_tool_sources(keyword: Optional[str] = None, login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ToolServices.list_skill_tool_sources(login_user, keyword))


@router.get("/list")
async def list_skill_tool_types(login_user: UserPayload = Depends(get_login_user)):
    data = await ToolServices(login_user=login_user).get_manage_tools(ToolPresetType.SKILL)
    return resp_200(data=data)


@router.post("")
async def create_skill_tool(request: Request, payload: ToolServices.SkillToolPayload,
                            login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=await ToolServices.create_skill_tool(request, login_user, payload))


@router.put("/{tool_type_id}")
async def update_skill_tool(tool_type_id: int, request: Request, payload: ToolServices.SkillToolPayload,
                            login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=await ToolServices.update_skill_tool(request, login_user, tool_type_id, payload))


@router.post("/{tool_id}/execute")
async def execute_skill_tool(tool_id: int, request_params: dict = Body(default={})):
    return resp_200(data=await ToolServices.execute_skill_tool(tool_id, request_params))
