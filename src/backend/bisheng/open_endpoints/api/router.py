from bisheng.open_endpoints.api.endpoints.assistant import router as assistant_router_rpc
from bisheng.open_endpoints.api.endpoints.chat import router as chat_router_rpc
from bisheng.open_endpoints.api.endpoints.filelib import router as filelib_router_rpc
from bisheng.open_endpoints.api.endpoints.flow import router as flow_router
from bisheng.open_endpoints.api.endpoints.rpc import router as rpc_router_rpc
from bisheng.open_endpoints.api.endpoints.workflow import router as workflow_router_rpc
from bisheng.open_endpoints.api.endpoints.workstation import router as workstation_router_rpc
from bisheng.open_endpoints.api.endpoints.schedule import router as schedule_router_rpc
from bisheng.open_endpoints.api.endpoints.skill_tool import router as skill_tool_router_rpc
from .endpoints.knowledge import router as knowledge_router_rpc
__all__ = [
    'knowledge_router_rpc', 'chat_router_rpc', 'rpc_router_rpc', 'flow_router',
    'assistant_router_rpc', 'workflow_router_rpc', 'workstation_router_rpc', 'filelib_router_rpc',
    'schedule_router_rpc', 'skill_tool_router_rpc'
]
