"""自愈引擎

故障检测 → 故障隔离 → 任务迁移 → 状态恢复 → 降级通告
"""

import time
import uuid
from enum import Enum

from pydantic import BaseModel, Field

from ..models.task import ArbitratedTask, TaskStatus
from .arbiter import ConflictArbiter
from .detector import ConflictDetector


class FaultType(str, Enum):
    HEARTBEAT_TIMEOUT = "heartbeat_timeout"
    TASK_TIMEOUT = "task_timeout"
    RESULT_ANOMALY = "result_anomaly"
    RESOURCE_EXHAUSTION = "resource_exhaustion"


class SelfHealingEvent(BaseModel):
    event_id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12])
    fault_agent_id: str
    fault_type: FaultType
    fault_time: str = Field(default_factory=lambda: str(int(time.time() * 1000)))
    affected_tasks: list[str] = Field(default_factory=list)
    replacement_agent_id: str = ""
    recovery_time_ms: int = 0
    success: bool = False


class SelfHealingEngine:
    """自愈引擎"""

    def __init__(self, arbiter: ConflictArbiter | None = None):
        self.arbiter = arbiter or ConflictArbiter()
        self.detector = ConflictDetector()
        self.heartbeat_timeout_ms: int = 3000
        self.task_timeout_ms: int = 30000
        self._heartbeats: dict[str, float] = {}
        self._checkpoints: dict[str, dict] = {}
        self.events: list[SelfHealingEvent] = []

    def heartbeat(self, agent_id: str):
        """接收智能体心跳"""
        self._heartbeats[agent_id] = time.time() * 1000

    def detect_faults(self, active_agents: list[str],
                      running_tasks: list[ArbitratedTask]) -> list[tuple[str, FaultType]]:
        """检测故障智能体"""
        now = time.time() * 1000
        faults: list[tuple[str, FaultType]] = []

        # 心跳超时检测
        for agent_id in active_agents:
            last = self._heartbeats.get(agent_id, 0)
            if last and (now - last) > self.heartbeat_timeout_ms:
                faults.append((agent_id, FaultType.HEARTBEAT_TIMEOUT))

        # 任务执行超时检测
        for task in running_tasks:
            if task.status == TaskStatus.RUNNING:
                if task.checkpoint:
                    started = task.checkpoint.get("started_at", 0)
                    if started and (now - float(started)) > self.task_timeout_ms:
                        if task.assigned_agent:
                            faults.append((task.assigned_agent, FaultType.TASK_TIMEOUT))

        return faults

    def isolate_fault(self, agent_id: str,
                      tasks: list[ArbitratedTask]) -> list[ArbitratedTask]:
        """隔离故障智能体：撤销其未完成任务"""
        affected = []
        for task in tasks:
            if task.assigned_agent == agent_id and task.status == TaskStatus.RUNNING:
                task.status = TaskStatus.FAILED
                # 保存检查点
                if task.checkpoint:
                    self._checkpoints[task.task_id] = task.checkpoint
                affected.append(task)
        return affected

    def migrate_tasks(self, affected_tasks: list[ArbitratedTask],
                      available_agents: list[str],
                      all_agent_capabilities: dict[str, dict[str, float]] | None = None) -> list[SelfHealingEvent]:
        """将受影响任务迁移到可用智能体"""
        events: list[SelfHealingEvent] = []
        if not available_agents:
            return events

        for task in affected_tasks:
            start_time = time.time() * 1000
            event = SelfHealingEvent(
                fault_agent_id=task.assigned_agent,
                fault_type=FaultType.HEARTBEAT_TIMEOUT,
                affected_tasks=[task.task_id],
            )

            # 寻找能力最匹配的替代智能体
            best_agent = None
            if all_agent_capabilities and task.required_capabilities:
                best_agent = self._find_best_match(
                    task.required_capabilities, all_agent_capabilities,
                    available_agents)
            else:
                best_agent = available_agents[0] if available_agents else None

            if best_agent:
                task.assigned_agent = best_agent
                task.status = TaskStatus.RUNNING
                task.checkpoint = self._checkpoints.get(task.task_id)
                event.replacement_agent_id = best_agent
                event.success = True
            else:
                event.success = False
                task.status = TaskStatus.FAILED

            event.recovery_time_ms = int(time.time() * 1000 - start_time)
            events.append(event)
            self.events.append(event)

        return events

    def heal(self, faulty_agent_id: str, tasks: list[ArbitratedTask],
             available_agents: list[str],
             capabilities: dict[str, dict[str, float]] | None = None) -> list[ArbitratedTask]:
        """完整自愈流程"""
        # 1. 隔离
        affected = self.isolate_fault(faulty_agent_id, tasks)

        # 2. 迁移
        if affected and available_agents:
            self.migrate_tasks(affected, available_agents, capabilities)

        # 3. 返回更新后的任务列表
        return tasks

    @staticmethod
    def _find_best_match(required: dict[str, float],
                         all_capabilities: dict[str, dict[str, float]],
                         available: list[str]) -> str | None:
        """寻找能力最匹配的可用智能体"""
        best_agent = None
        best_score = -1.0
        for agent_id in available:
            caps = all_capabilities.get(agent_id, {})
            if not caps:
                continue
            score = 0.0
            count = 0
            for dim, req_val in required.items():
                agent_val = caps.get(dim, 0)
                score += 1.0 - abs(agent_val - req_val)
                count += 1
            if count > 0:
                score /= count
                if score > best_score:
                    best_score = score
                    best_agent = agent_id
        return best_agent
