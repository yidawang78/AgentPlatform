from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from bisheng.database.models.schedule import (
    ComputeAllocation,
    ComputeJob,
    DispatchLog,
    DispatchRun,
    DispatchTask,
    ManagedResource,
    ResourceStatus,
    ScheduleDao,
    TaskStatus,
)


class ResourcePayload(BaseModel):
    name: str
    node_type: str = "edge"
    device_type: str = ""
    ip: str = ""
    region: str = ""
    status: str = ResourceStatus.ONLINE.value
    capabilities: List[str] = Field(default_factory=list)
    cpu_usage: float = 0
    gpu_usage: float = 0
    memory_usage: float = 0
    privacy_level: int = 1
    network_latency_ms: int = 20
    cache_keys: List[str] = Field(default_factory=list)
    metadata: Dict[str, Any] = Field(default_factory=dict)


class DispatchTaskPayload(BaseModel):
    name: str
    description: str = ""
    task_type: str = "inference"
    urgency: int = 3
    privacy_level: int = 1
    required_capabilities: List[str] = Field(default_factory=list)
    estimated_cpu: float = 10
    estimated_gpu: float = 0
    estimated_memory: float = 10
    prefer_cache_keys: List[str] = Field(default_factory=list)
    payload: Dict[str, Any] = Field(default_factory=dict)


class ComputeJobPayload(BaseModel):
    name: str
    description: str = ""
    required_cpu: float = 10
    required_gpu: float = 0
    required_memory: float = 10
    priority: int = 3
    payload: Dict[str, Any] = Field(default_factory=dict)


class ScheduleService:
    @classmethod
    def list_resources(cls, keyword: Optional[str], node_type: Optional[str], status: Optional[str]):
        return ScheduleDao.list_resources(keyword, node_type, status)

    @classmethod
    def create_resource(cls, payload: ResourcePayload):
        data = payload.model_dump()
        data["extra_data"] = data.pop("metadata", {})
        resource = ManagedResource(**data, last_seen=datetime.now())
        return ScheduleDao.save(resource)

    @classmethod
    def update_resource(cls, resource_id: str, payload: ResourcePayload):
        resource = ScheduleDao.get_resource(resource_id)
        if not resource:
            return None
        data = payload.model_dump()
        data["extra_data"] = data.pop("metadata", {})
        for key, value in data.items():
            setattr(resource, key, value)
        resource.last_seen = datetime.now()
        return ScheduleDao.save(resource)

    @classmethod
    def heartbeat(cls, resource_id: str, payload: Dict[str, Any]):
        resource = ScheduleDao.get_resource(resource_id)
        if not resource:
            return None
        if "metadata" in payload:
            payload["extra_data"] = payload.pop("metadata")
        for key in ["status", "cpu_usage", "gpu_usage", "memory_usage", "network_latency_ms", "capabilities", "cache_keys", "extra_data"]:
            if key in payload:
                setattr(resource, key, payload[key])
        resource.last_seen = datetime.now()
        return ScheduleDao.save(resource)

    @classmethod
    def delete_resource(cls, resource_id: str):
        return ScheduleDao.delete_resource(resource_id)

    @classmethod
    def create_task(cls, payload: DispatchTaskPayload, user_id: Optional[int] = None):
        task = DispatchTask(**payload.model_dump(), user_id=user_id)
        return ScheduleDao.save(task)

    @classmethod
    def list_tasks(cls, status: Optional[str], keyword: Optional[str]):
        return ScheduleDao.list_tasks(status, keyword)

    @classmethod
    def dispatch_task(cls, task_id: str):
        task = ScheduleDao.get_task(task_id)
        if not task:
            return None
        resources = ScheduleDao.list_resources(status=ResourceStatus.ONLINE.value)
        ranked = cls._rank_resources(task, resources)
        if not ranked:
            task.status = TaskStatus.FAILED.value
            ScheduleDao.save(task)
            log = DispatchLog(
                task_id=task.id,
                level="error",
                message="未找到满足隐私、能力和资源约束的可用节点",
                detail={"required_capabilities": task.required_capabilities, "privacy_level": task.privacy_level},
            )
            ScheduleDao.save(log)
            return {"task": task, "run": None, "logs": [log], "candidates": []}

        selected = ranked[0]
        resource = selected["resource"]
        task.status = TaskStatus.DISPATCHED.value
        ScheduleDao.save(task)
        run = DispatchRun(
            task_id=task.id,
            resource_id=resource.id,
            resource_name=resource.name,
            score=selected["score"],
            decision=selected["detail"],
            status=TaskStatus.DISPATCHED.value,
            started_at=datetime.now(),
        )
        run = ScheduleDao.save(run)
        log = DispatchLog(
            task_id=task.id,
            run_id=run.id,
            message=f"任务已调度到 {resource.name}",
            detail=selected["detail"],
        )
        ScheduleDao.save(log)
        return {"task": task, "run": run, "logs": [log], "candidates": [cls._candidate_view(item) for item in ranked[:5]]}

    @classmethod
    def cancel_task(cls, task_id: str):
        task = ScheduleDao.get_task(task_id)
        if not task:
            return None
        task.status = TaskStatus.CANCELED.value
        return ScheduleDao.save(task)

    @classmethod
    def task_detail(cls, task_id: str):
        task = ScheduleDao.get_task(task_id)
        if not task:
            return None
        return {
            "task": task,
            "runs": ScheduleDao.list_runs(task_id),
            "logs": ScheduleDao.list_logs(task_id),
        }

    @classmethod
    def create_compute_job(cls, payload: ComputeJobPayload, user_id: Optional[int] = None):
        job = ComputeJob(**payload.model_dump(), user_id=user_id)
        return ScheduleDao.save(job)

    @classmethod
    def list_compute_jobs(cls, status: Optional[str], keyword: Optional[str]):
        return ScheduleDao.list_compute_jobs(status, keyword)

    @classmethod
    def allocate_compute(cls, job_id: str):
        job = ScheduleDao.get_compute_job(job_id)
        if not job:
            return None
        resources = ScheduleDao.list_resources(status=ResourceStatus.ONLINE.value)
        candidates = []
        for resource in resources:
            available_cpu = max(0, 100 - resource.cpu_usage)
            available_gpu = max(0, 100 - resource.gpu_usage)
            available_memory = max(0, 100 - resource.memory_usage)
            if available_cpu < job.required_cpu or available_gpu < job.required_gpu or available_memory < job.required_memory:
                continue
            load_score = (available_cpu * 0.35) + (available_gpu * 0.45) + (available_memory * 0.2)
            priority_boost = job.priority * 2
            candidates.append({
                "resource": resource,
                "score": round(load_score + priority_boost, 2),
                "detail": {
                    "available_cpu": available_cpu,
                    "available_gpu": available_gpu,
                    "available_memory": available_memory,
                    "strategy": "least_loaded",
                },
            })
        candidates.sort(key=lambda item: item["score"], reverse=True)
        if not candidates:
            job.status = TaskStatus.FAILED.value
            ScheduleDao.save(job)
            return {"job": job, "allocation": None, "candidates": []}
        selected = candidates[0]
        resource = selected["resource"]
        job.status = TaskStatus.DISPATCHED.value
        ScheduleDao.save(job)
        allocation = ComputeAllocation(
            job_id=job.id,
            resource_id=resource.id,
            allocated_cpu=job.required_cpu,
            allocated_gpu=job.required_gpu,
            allocated_memory=job.required_memory,
            decision=selected["detail"],
        )
        allocation = ScheduleDao.save(allocation)
        return {"job": job, "allocation": allocation, "candidates": [cls._candidate_view(item) for item in candidates[:5]]}

    @classmethod
    def list_allocations(cls, job_id: Optional[str]):
        return ScheduleDao.list_allocations(job_id)

    @classmethod
    def summary(cls):
        return ScheduleDao.summary()

    @classmethod
    def _rank_resources(cls, task: DispatchTask, resources: List[ManagedResource]):
        ranked = []
        required = set(task.required_capabilities or [])
        preferred_cache = set(task.prefer_cache_keys or [])
        for resource in resources:
            capabilities = set(resource.capabilities or [])
            if required and not required.issubset(capabilities):
                continue
            if task.privacy_level >= 4 and resource.node_type == "cloud":
                continue
            if resource.privacy_level < task.privacy_level:
                continue
            available_cpu = max(0, 100 - resource.cpu_usage)
            available_gpu = max(0, 100 - resource.gpu_usage)
            available_memory = max(0, 100 - resource.memory_usage)
            if available_cpu < task.estimated_cpu or available_gpu < task.estimated_gpu or available_memory < task.estimated_memory:
                continue
            cache_hit = len(preferred_cache.intersection(set(resource.cache_keys or [])))
            privacy_score = 30 if task.privacy_level >= 4 and resource.node_type in {"terminal", "edge"} else resource.privacy_level * 4
            load_score = available_cpu * 0.18 + available_gpu * 0.18 + available_memory * 0.12
            network_score = max(0, 100 - resource.network_latency_ms) * 0.12
            urgency_score = task.urgency * 3
            cache_score = cache_hit * 8
            cost_penalty = 8 if resource.node_type == "cloud" else 0
            score = round(privacy_score + load_score + network_score + urgency_score + cache_score - cost_penalty, 2)
            ranked.append({
                "resource": resource,
                "score": score,
                "detail": {
                    "privacy_score": privacy_score,
                    "load_score": round(load_score, 2),
                    "network_score": round(network_score, 2),
                    "urgency_score": urgency_score,
                    "cache_score": cache_score,
                    "cost_penalty": cost_penalty,
                    "matched_capabilities": list(required.intersection(capabilities)) if required else list(capabilities),
                },
            })
        ranked.sort(key=lambda item: item["score"], reverse=True)
        return ranked

    @classmethod
    def _candidate_view(cls, item: Dict[str, Any]):
        resource = item["resource"]
        return {
            "resource_id": resource.id,
            "resource_name": resource.name,
            "node_type": resource.node_type,
            "score": item["score"],
            "decision": item["detail"],
        }
