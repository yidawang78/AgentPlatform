"""效果度量系统

7 项 KPI：任务完成率、平均完成时间、冲突发生率、仲裁成功率、自愈成功率、资源利用率、降级执行率
"""

import time

from pydantic import BaseModel, Field

from ..models.task import ArbitratedTask, TaskStatus, Conflict


class MetricsSnapshot(BaseModel):
    """单次度量快照"""
    timestamp: str = Field(default_factory=lambda: str(int(time.time() * 1000)))
    task_completion_rate: float = 0.0
    avg_completion_time_ms: float = 0.0
    conflict_rate: float = 0.0
    arbitration_success_rate: float = 0.0
    self_healing_success_rate: float = 0.0
    resource_utilization: float = 0.0
    degraded_rate: float = 0.0
    total_tasks: int = 0
    total_conflicts: int = 0
    total_healing_events: int = 0


class MetricsCollector:
    """度量收集器

    支持对比实验模式：记录两套调度方案（传统 vs 仲裁）的指标差异
    """

    def __init__(self):
        self.history: list[MetricsSnapshot] = []
        self._task_start_times: dict[str, float] = {}
        self._task_end_times: dict[str, float] = {}
        self._conflict_log: list[Conflict] = []
        self._arbitration_results: dict[str, bool] = {}  # conflict_id -> resolved
        self._healing_results: dict[str, bool] = {}  # event_id -> success

        # A/B 对比模式
        self._baseline_history: list[MetricsSnapshot] = []

    def record_task_start(self, task_id: str):
        self._task_start_times[task_id] = time.time() * 1000

    def record_task_end(self, task_id: str, status: TaskStatus):
        self._task_end_times[task_id] = time.time() * 1000

    def record_conflict(self, conflict: Conflict):
        self._conflict_log.append(conflict)

    def record_arbitration(self, conflict_id: str, resolved: bool):
        self._arbitration_results[conflict_id] = resolved

    def record_healing(self, event_id: str, success: bool):
        self._healing_results[event_id] = success

    def collect(self, tasks: list[ArbitratedTask], agent_count: int) -> MetricsSnapshot:
        """收集当前批次度量"""
        total = len(tasks)
        if total == 0:
            return MetricsSnapshot()

        completed = sum(1 for t in tasks if t.status in (TaskStatus.SUCCESS, TaskStatus.DEGRADED))
        failed = sum(1 for t in tasks if t.status == TaskStatus.FAILED)
        degraded = sum(1 for t in tasks if t.status == TaskStatus.DEGRADED)

        # 平均完成时间
        completion_times = []
        for t in tasks:
            start = self._task_start_times.get(t.task_id)
            end = self._task_end_times.get(t.task_id)
            if start and end:
                completion_times.append(end - start)

        avg_time = sum(completion_times) / len(completion_times) if completion_times else 0.0

        # 冲突发生率
        conflict_rate = len(self._conflict_log) / total if total > 0 else 0.0

        # 仲裁成功率
        arb_success = sum(1 for v in self._arbitration_results.values() if v)
        arb_total = len(self._arbitration_results)
        arb_rate = arb_success / arb_total if arb_total > 0 else 1.0

        # 自愈成功率
        heal_success = sum(1 for v in self._healing_results.values() if v)
        heal_total = len(self._healing_results)
        heal_rate = heal_success / heal_total if heal_total > 0 else 1.0

        # 资源利用率
        active = len({t.assigned_agent for t in tasks if t.status == TaskStatus.RUNNING
                      and t.assigned_agent})
        util = active / agent_count if agent_count > 0 else 0.0

        # 降级执行率
        degraded_rate = degraded / total if total > 0 else 0.0

        snapshot = MetricsSnapshot(
            task_completion_rate=(completed / total) if total > 0 else 1.0,
            avg_completion_time_ms=avg_time,
            conflict_rate=conflict_rate,
            arbitration_success_rate=arb_rate,
            self_healing_success_rate=heal_rate,
            resource_utilization=util,
            degraded_rate=degraded_rate,
            total_tasks=total,
            total_conflicts=len(self._conflict_log),
            total_healing_events=len(self._healing_results),
        )
        self.history.append(snapshot)
        return snapshot

    def baseline_collect(self, tasks: list[ArbitratedTask], agent_count: int) -> MetricsSnapshot:
        """传统模式度量（用于对比）"""
        snapshot = self.collect(tasks, agent_count)
        self._baseline_history.append(snapshot)
        return snapshot

    def compare(self) -> dict:
        """仲裁 vs 传统 对比报告"""
        if not self.history or not self._baseline_history:
            return {"error": "需要两组度量数据进行对比"}
        last_arb = self.history[-1]
        last_base = self._baseline_history[-1]

        def pct_change(new, old):
            if old == 0:
                return float("inf") if new > 0 else 0.0
            return ((new - old) / old) * 100

        return {
            "task_completion_rate": {
                "baseline": last_base.task_completion_rate,
                "arbitrated": last_arb.task_completion_rate,
                "change_pct": pct_change(last_arb.task_completion_rate, last_base.task_completion_rate),
            },
            "avg_completion_time_ms": {
                "baseline": last_base.avg_completion_time_ms,
                "arbitrated": last_arb.avg_completion_time_ms,
                "change_pct": pct_change(last_arb.avg_completion_time_ms, last_base.avg_completion_time_ms),
                "target": "降低 ≥ 10%",
            },
            "conflict_rate": {
                "baseline": last_base.conflict_rate,
                "arbitrated": last_arb.conflict_rate,
                "change_pct": pct_change(last_arb.conflict_rate, last_base.conflict_rate),
                "target": "≤ 5%",
            },
            "degraded_rate": {
                "baseline": last_base.degraded_rate,
                "arbitrated": last_arb.degraded_rate,
                "target": "≤ 10%",
            },
            "resource_utilization": {
                "baseline": last_base.resource_utilization,
                "arbitrated": last_arb.resource_utilization,
                "target": "≥ 80%",
            },
        }

    def reset(self):
        self._task_start_times.clear()
        self._task_end_times.clear()
        self._conflict_log.clear()
        self._arbitration_results.clear()
        self._healing_results.clear()


collector = MetricsCollector()
