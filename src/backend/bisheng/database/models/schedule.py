from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional

from sqlalchemy import Column, DateTime, Float, Integer, JSON, String, Text, func, text
from sqlmodel import Field, select

from bisheng.common.models.base import SQLModelSerializable
from bisheng.core.database import get_sync_db_session
from bisheng.utils import generate_uuid


class ResourceNodeType(str, Enum):
    TERMINAL = "terminal"
    EDGE = "edge"
    CLOUD = "cloud"


class ResourceStatus(str, Enum):
    ONLINE = "online"
    BUSY = "busy"
    OFFLINE = "offline"
    MAINTENANCE = "maintenance"


class TaskStatus(str, Enum):
    PENDING = "pending"
    DISPATCHED = "dispatched"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELED = "canceled"


class ManagedResourceBase(SQLModelSerializable):
    name: str = Field(sa_column=Column(String(length=128), index=True))
    node_type: str = Field(default=ResourceNodeType.EDGE.value, sa_column=Column(String(length=32), index=True))
    device_type: Optional[str] = Field(default="", sa_column=Column(String(length=64), index=True))
    ip: Optional[str] = Field(default="", sa_column=Column(String(length=64), index=True))
    region: Optional[str] = Field(default="", sa_column=Column(String(length=128), index=True))
    status: str = Field(default=ResourceStatus.ONLINE.value, sa_column=Column(String(length=32), index=True))
    capabilities: Optional[List[str]] = Field(default_factory=list, sa_column=Column(JSON))
    cpu_usage: float = Field(default=0, sa_column=Column(Float))
    gpu_usage: float = Field(default=0, sa_column=Column(Float))
    memory_usage: float = Field(default=0, sa_column=Column(Float))
    privacy_level: int = Field(default=1, sa_column=Column(Integer, index=True))
    network_latency_ms: int = Field(default=20, sa_column=Column(Integer))
    cache_keys: Optional[List[str]] = Field(default_factory=list, sa_column=Column(JSON))
    extra_data: Optional[Dict[str, Any]] = Field(default_factory=dict, sa_column=Column("metadata", JSON))
    last_seen: Optional[datetime] = Field(default=None, sa_column=Column(DateTime, index=True))
    create_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")))
    update_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")))


class ManagedResource(ManagedResourceBase, table=True):
    __tablename__ = "managed_resource"
    id: str = Field(default_factory=generate_uuid, sa_column=Column(String(length=64), primary_key=True))


class DispatchTaskBase(SQLModelSerializable):
    name: str = Field(sa_column=Column(String(length=128), index=True))
    description: Optional[str] = Field(default="", sa_column=Column(Text))
    task_type: Optional[str] = Field(default="inference", sa_column=Column(String(length=64), index=True))
    urgency: int = Field(default=3, sa_column=Column(Integer, index=True))
    privacy_level: int = Field(default=1, sa_column=Column(Integer, index=True))
    required_capabilities: Optional[List[str]] = Field(default_factory=list, sa_column=Column(JSON))
    estimated_cpu: float = Field(default=10, sa_column=Column(Float))
    estimated_gpu: float = Field(default=0, sa_column=Column(Float))
    estimated_memory: float = Field(default=10, sa_column=Column(Float))
    prefer_cache_keys: Optional[List[str]] = Field(default_factory=list, sa_column=Column(JSON))
    payload: Optional[Dict[str, Any]] = Field(default_factory=dict, sa_column=Column(JSON))
    status: str = Field(default=TaskStatus.PENDING.value, sa_column=Column(String(length=32), index=True))
    result_ref: Optional[str] = Field(default="", sa_column=Column(String(length=512)))
    user_id: Optional[int] = Field(default=None, index=True)
    create_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")))
    update_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")))


class DispatchTask(DispatchTaskBase, table=True):
    __tablename__ = "dispatch_task"
    id: str = Field(default_factory=generate_uuid, sa_column=Column(String(length=64), primary_key=True))


class DispatchRunBase(SQLModelSerializable):
    task_id: str = Field(sa_column=Column(String(length=64), index=True))
    resource_id: Optional[str] = Field(default="", sa_column=Column(String(length=64), index=True))
    resource_name: Optional[str] = Field(default="", sa_column=Column(String(length=128)))
    score: float = Field(default=0, sa_column=Column(Float))
    decision: Optional[Dict[str, Any]] = Field(default_factory=dict, sa_column=Column(JSON))
    status: str = Field(default=TaskStatus.DISPATCHED.value, sa_column=Column(String(length=32), index=True))
    started_at: Optional[datetime] = Field(default=None, sa_column=Column(DateTime))
    finished_at: Optional[datetime] = Field(default=None, sa_column=Column(DateTime))
    create_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")))


class DispatchRun(DispatchRunBase, table=True):
    __tablename__ = "dispatch_run"
    id: str = Field(default_factory=generate_uuid, sa_column=Column(String(length=64), primary_key=True))


class DispatchLogBase(SQLModelSerializable):
    task_id: str = Field(sa_column=Column(String(length=64), index=True))
    run_id: Optional[str] = Field(default="", sa_column=Column(String(length=64), index=True))
    level: str = Field(default="info", sa_column=Column(String(length=16), index=True))
    message: str = Field(sa_column=Column(Text))
    detail: Optional[Dict[str, Any]] = Field(default_factory=dict, sa_column=Column(JSON))
    create_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP"), index=True))


class DispatchLog(DispatchLogBase, table=True):
    __tablename__ = "dispatch_log"
    id: Optional[int] = Field(default=None, primary_key=True)


class ComputeJobBase(SQLModelSerializable):
    name: str = Field(sa_column=Column(String(length=128), index=True))
    description: Optional[str] = Field(default="", sa_column=Column(Text))
    required_cpu: float = Field(default=10, sa_column=Column(Float))
    required_gpu: float = Field(default=0, sa_column=Column(Float))
    required_memory: float = Field(default=10, sa_column=Column(Float))
    priority: int = Field(default=3, sa_column=Column(Integer, index=True))
    status: str = Field(default=TaskStatus.PENDING.value, sa_column=Column(String(length=32), index=True))
    payload: Optional[Dict[str, Any]] = Field(default_factory=dict, sa_column=Column(JSON))
    user_id: Optional[int] = Field(default=None, index=True)
    create_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")))
    update_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP")))


class ComputeJob(ComputeJobBase, table=True):
    __tablename__ = "compute_job"
    id: str = Field(default_factory=generate_uuid, sa_column=Column(String(length=64), primary_key=True))


class ComputeAllocationBase(SQLModelSerializable):
    job_id: str = Field(sa_column=Column(String(length=64), index=True))
    resource_id: Optional[str] = Field(default="", sa_column=Column(String(length=64), index=True))
    allocated_cpu: float = Field(default=0, sa_column=Column(Float))
    allocated_gpu: float = Field(default=0, sa_column=Column(Float))
    allocated_memory: float = Field(default=0, sa_column=Column(Float))
    strategy: Optional[str] = Field(default="least_loaded", sa_column=Column(String(length=64)))
    status: str = Field(default=TaskStatus.DISPATCHED.value, sa_column=Column(String(length=32), index=True))
    decision: Optional[Dict[str, Any]] = Field(default_factory=dict, sa_column=Column(JSON))
    create_time: Optional[datetime] = Field(default=None, sa_column=Column(
        DateTime, nullable=False, server_default=text("CURRENT_TIMESTAMP")))


class ComputeAllocation(ComputeAllocationBase, table=True):
    __tablename__ = "compute_allocation"
    id: str = Field(default_factory=generate_uuid, sa_column=Column(String(length=64), primary_key=True))


class ScheduleDao:
    @classmethod
    def list_resources(cls, keyword: str | None = None, node_type: str | None = None, status: str | None = None):
        with get_sync_db_session() as session:
            statement = select(ManagedResource)
            if keyword:
                statement = statement.where(ManagedResource.name.like(f"%{keyword}%") | ManagedResource.ip.like(f"%{keyword}%"))
            if node_type:
                statement = statement.where(ManagedResource.node_type == node_type)
            if status:
                statement = statement.where(ManagedResource.status == status)
            statement = statement.order_by(ManagedResource.update_time.desc())
            return session.exec(statement).all()

    @classmethod
    def get_resource(cls, resource_id: str):
        with get_sync_db_session() as session:
            return session.get(ManagedResource, resource_id)

    @classmethod
    def save(cls, obj):
        with get_sync_db_session() as session:
            session.add(obj)
            session.commit()
            session.refresh(obj)
            return obj

    @classmethod
    def delete_resource(cls, resource_id: str) -> bool:
        with get_sync_db_session() as session:
            obj = session.get(ManagedResource, resource_id)
            if not obj:
                return False
            session.delete(obj)
            session.commit()
            return True

    @classmethod
    def list_tasks(cls, status: str | None = None, keyword: str | None = None):
        with get_sync_db_session() as session:
            statement = select(DispatchTask)
            if status:
                statement = statement.where(DispatchTask.status == status)
            if keyword:
                statement = statement.where(DispatchTask.name.like(f"%{keyword}%"))
            statement = statement.order_by(DispatchTask.update_time.desc())
            return session.exec(statement).all()

    @classmethod
    def get_task(cls, task_id: str):
        with get_sync_db_session() as session:
            return session.get(DispatchTask, task_id)

    @classmethod
    def list_runs(cls, task_id: str | None = None):
        with get_sync_db_session() as session:
            statement = select(DispatchRun)
            if task_id:
                statement = statement.where(DispatchRun.task_id == task_id)
            statement = statement.order_by(DispatchRun.create_time.desc())
            return session.exec(statement).all()

    @classmethod
    def list_logs(cls, task_id: str | None = None):
        with get_sync_db_session() as session:
            statement = select(DispatchLog)
            if task_id:
                statement = statement.where(DispatchLog.task_id == task_id)
            statement = statement.order_by(DispatchLog.create_time.desc())
            return session.exec(statement).all()

    @classmethod
    def list_compute_jobs(cls, status: str | None = None, keyword: str | None = None):
        with get_sync_db_session() as session:
            statement = select(ComputeJob)
            if status:
                statement = statement.where(ComputeJob.status == status)
            if keyword:
                statement = statement.where(ComputeJob.name.like(f"%{keyword}%"))
            statement = statement.order_by(ComputeJob.update_time.desc())
            return session.exec(statement).all()

    @classmethod
    def get_compute_job(cls, job_id: str):
        with get_sync_db_session() as session:
            return session.get(ComputeJob, job_id)

    @classmethod
    def list_allocations(cls, job_id: str | None = None):
        with get_sync_db_session() as session:
            statement = select(ComputeAllocation)
            if job_id:
                statement = statement.where(ComputeAllocation.job_id == job_id)
            statement = statement.order_by(ComputeAllocation.create_time.desc())
            return session.exec(statement).all()

    @classmethod
    def summary(cls) -> Dict[str, Any]:
        with get_sync_db_session() as session:
            resources = session.exec(select(ManagedResource)).all()
            tasks = session.exec(select(DispatchTask)).all()
            jobs = session.exec(select(ComputeJob)).all()
            allocations = session.exec(select(ComputeAllocation)).all()
        active_resources = [item for item in resources if item.status in {ResourceStatus.ONLINE.value, ResourceStatus.BUSY.value}]
        avg_latency = int(sum((item.network_latency_ms or 0) for item in active_resources) / len(active_resources)) if active_resources else 0

        def count_by(items, field: str):
            result: Dict[str, int] = {}
            for item in items:
                key = getattr(item, field, None) or "unknown"
                result[key] = result.get(key, 0) + 1
            return [{"name": key, "value": value} for key, value in result.items()]

        load_buckets: Dict[str, Dict[str, float]] = {}
        for resource in resources:
            bucket = load_buckets.setdefault(resource.node_type or "unknown", {
                "count": 0,
                "cpu": 0,
                "gpu": 0,
                "memory": 0,
            })
            bucket["count"] += 1
            bucket["cpu"] += resource.cpu_usage or 0
            bucket["gpu"] += resource.gpu_usage or 0
            bucket["memory"] += resource.memory_usage or 0
        avg_load_by_type = [
            {
                "name": node_type,
                "cpu": round(values["cpu"] / values["count"], 2) if values["count"] else 0,
                "gpu": round(values["gpu"] / values["count"], 2) if values["count"] else 0,
                "memory": round(values["memory"] / values["count"], 2) if values["count"] else 0,
            }
            for node_type, values in load_buckets.items()
        ]

        resource_map = {item.id: item.name for item in resources}
        allocation_buckets: Dict[str, Dict[str, Any]] = {}
        for allocation in allocations:
            resource_id = allocation.resource_id or "unknown"
            bucket = allocation_buckets.setdefault(resource_id, {
                "resource_id": resource_id,
                "resource_name": resource_map.get(resource_id, resource_id),
                "value": 0,
                "allocated_cpu": 0,
                "allocated_gpu": 0,
                "allocated_memory": 0,
            })
            bucket["value"] += 1
            bucket["allocated_cpu"] += allocation.allocated_cpu or 0
            bucket["allocated_gpu"] += allocation.allocated_gpu or 0
            bucket["allocated_memory"] += allocation.allocated_memory or 0
        return {
            "total_resources": len(resources),
            "active_resources": len(active_resources),
            "scheduled_tasks": len(tasks),
            "compute_jobs": len(jobs),
            "avg_latency": avg_latency,
            "avg_cpu_usage": round(sum((item.cpu_usage or 0) for item in resources) / len(resources), 2) if resources else 0,
            "avg_gpu_usage": round(sum((item.gpu_usage or 0) for item in resources) / len(resources), 2) if resources else 0,
            "resources_by_type": count_by(resources, "node_type"),
            "resources_by_status": count_by(resources, "status"),
            "avg_load_by_type": avg_load_by_type,
            "tasks_by_status": count_by(tasks, "status"),
            "compute_jobs_by_status": count_by(jobs, "status"),
            "allocations_by_resource": list(allocation_buckets.values()),
        }
