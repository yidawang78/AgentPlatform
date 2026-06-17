from typing import Optional

from fastapi import APIRouter, Body, Query

from bisheng.api.services.schedule import ComputeJobPayload, DispatchTaskPayload, ResourcePayload, ScheduleService
from bisheng.api.v1.schemas import resp_200
from bisheng.common.errcode.http_error import NotFoundError


router = APIRouter(prefix="/schedule", tags=["OpenSchedule"])


@router.get("/summary")
def summary():
    return resp_200(data=ScheduleService.summary())


@router.get("/resources")
def list_resources(keyword: Optional[str] = Query(default=None),
                   node_type: Optional[str] = Query(default=None),
                   status: Optional[str] = Query(default=None)):
    return resp_200(data=ScheduleService.list_resources(keyword, node_type, status))


@router.post("/resources")
def create_resource(payload: ResourcePayload):
    return resp_200(data=ScheduleService.create_resource(payload))


@router.post("/resources/{resource_id}/heartbeat")
def heartbeat(resource_id: str, payload: dict = Body(default={})):
    resource = ScheduleService.heartbeat(resource_id, payload)
    if not resource:
        raise NotFoundError.http_exception()
    return resp_200(data=resource)


@router.get("/tasks")
def list_tasks(status: Optional[str] = Query(default=None), keyword: Optional[str] = Query(default=None)):
    return resp_200(data=ScheduleService.list_tasks(status, keyword))


@router.post("/tasks")
def create_task(payload: DispatchTaskPayload):
    task = ScheduleService.create_task(payload)
    return resp_200(data=ScheduleService.dispatch_task(task.id))


@router.post("/tasks/{task_id}/dispatch")
def dispatch_task(task_id: str):
    result = ScheduleService.dispatch_task(task_id)
    if not result:
        raise NotFoundError.http_exception()
    return resp_200(data=result)


@router.get("/compute/jobs")
def list_compute_jobs(status: Optional[str] = Query(default=None), keyword: Optional[str] = Query(default=None)):
    return resp_200(data=ScheduleService.list_compute_jobs(status, keyword))


@router.post("/compute/jobs")
def create_compute_job(payload: ComputeJobPayload):
    job = ScheduleService.create_compute_job(payload)
    return resp_200(data=ScheduleService.allocate_compute(job.id))


@router.get("/compute/allocations")
def list_allocations(job_id: Optional[str] = Query(default=None)):
    return resp_200(data=ScheduleService.list_allocations(job_id))
