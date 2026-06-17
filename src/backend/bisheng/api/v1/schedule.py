from typing import Optional

from fastapi import APIRouter, Body, Depends, Query

from bisheng.api.services.schedule import ComputeJobPayload, DispatchTaskPayload, ResourcePayload, ScheduleService
from bisheng.api.services.user_service import UserPayload, get_login_user
from bisheng.api.v1.schemas import resp_200
from bisheng.common.errcode.http_error import NotFoundError


router = APIRouter(prefix="/schedule", tags=["Schedule"])


@router.get("/summary")
def summary(login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.summary())


@router.get("/resources")
def list_resources(
        keyword: Optional[str] = Query(default=None),
        node_type: Optional[str] = Query(default=None),
        status: Optional[str] = Query(default=None),
        login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.list_resources(keyword, node_type, status))


@router.post("/resources")
def create_resource(payload: ResourcePayload, login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.create_resource(payload))


@router.put("/resources/{resource_id}")
def update_resource(resource_id: str, payload: ResourcePayload, login_user: UserPayload = Depends(get_login_user)):
    resource = ScheduleService.update_resource(resource_id, payload)
    if not resource:
        raise NotFoundError.http_exception()
    return resp_200(data=resource)


@router.post("/resources/{resource_id}/heartbeat")
def resource_heartbeat(resource_id: str, payload: dict = Body(default={}),
                       login_user: UserPayload = Depends(get_login_user)):
    resource = ScheduleService.heartbeat(resource_id, payload)
    if not resource:
        raise NotFoundError.http_exception()
    return resp_200(data=resource)


@router.delete("/resources/{resource_id}")
def delete_resource(resource_id: str, login_user: UserPayload = Depends(get_login_user)):
    ScheduleService.delete_resource(resource_id)
    return resp_200()


@router.get("/tasks")
def list_tasks(status: Optional[str] = Query(default=None), keyword: Optional[str] = Query(default=None),
               login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.list_tasks(status, keyword))


@router.post("/tasks")
def create_task(payload: DispatchTaskPayload, login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.create_task(payload, login_user.user_id))


@router.get("/tasks/{task_id}")
def task_detail(task_id: str, login_user: UserPayload = Depends(get_login_user)):
    detail = ScheduleService.task_detail(task_id)
    if not detail:
        raise NotFoundError.http_exception()
    return resp_200(data=detail)


@router.post("/tasks/{task_id}/dispatch")
def dispatch_task(task_id: str, login_user: UserPayload = Depends(get_login_user)):
    result = ScheduleService.dispatch_task(task_id)
    if not result:
        raise NotFoundError.http_exception()
    return resp_200(data=result)


@router.post("/tasks/{task_id}/cancel")
def cancel_task(task_id: str, login_user: UserPayload = Depends(get_login_user)):
    task = ScheduleService.cancel_task(task_id)
    if not task:
        raise NotFoundError.http_exception()
    return resp_200(data=task)


@router.get("/compute/jobs")
def list_compute_jobs(status: Optional[str] = Query(default=None), keyword: Optional[str] = Query(default=None),
                      login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.list_compute_jobs(status, keyword))


@router.post("/compute/jobs")
def create_compute_job(payload: ComputeJobPayload, login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.create_compute_job(payload, login_user.user_id))


@router.post("/compute/jobs/{job_id}/allocate")
def allocate_compute(job_id: str, login_user: UserPayload = Depends(get_login_user)):
    result = ScheduleService.allocate_compute(job_id)
    if not result:
        raise NotFoundError.http_exception()
    return resp_200(data=result)


@router.get("/compute/allocations")
def list_allocations(job_id: Optional[str] = Query(default=None), login_user: UserPayload = Depends(get_login_user)):
    return resp_200(data=ScheduleService.list_allocations(job_id))
