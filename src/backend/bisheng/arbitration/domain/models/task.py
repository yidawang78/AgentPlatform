"""仲裁任务模型与优先级评估器"""

from enum import Enum

from pydantic import BaseModel, Field


class TaskPriority(str, Enum):
    CRITICAL = "critical"
    HIGH = "high"
    NORMAL = "normal"
    LOW = "low"
    BACKGROUND = "background"


class TaskStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    CANCELLED = "cancelled"
    DEGRADED = "degraded"


class ArbitratedTask(BaseModel):
    """仲裁任务"""
    task_id: str
    name: str
    required_capabilities: dict[str, float] = Field(default_factory=dict,
                                                     description= "所需能力维度的最低要求")
    assigned_agent: str = Field(default="", description="分配的智能体 ID")
    status: TaskStatus = TaskStatus.PENDING
    priority_score: float = Field(default=0.0, description="综合优先级分数")

    # 优先级评估维度
    urgency: float = Field(default=0.5, ge=0, le=1, description="紧急度")
    importance: TaskPriority = Field(default=TaskPriority.NORMAL, description="重要性等级")
    resource_count: int = Field(default=1, ge=0, description="所需资源数量")
    user_preference: float = Field(default=0.5, ge=0, le=1, description="用户偏好权重")
    energy_cost_w: float = Field(default=0.0, ge=0, description="预估能耗（瓦）")
    safety_relevant: bool = Field(default=False, description="是否涉及安全")
    has_time_window: bool = Field(default=False, description="是否限定时间窗口")

    # 可调度的智能体候选列表
    candidate_agents: list[str] = Field(default_factory=list)

    # 检查点（用于自愈恢复）
    checkpoint: dict | None = Field(default=None, description="任务状态检查点")


class Conflict(BaseModel):
    """冲突记录"""
    conflict_id: str
    conflict_type: str = Field(description="resource | capability | temporal | spatial | energy")
    task_ids: list[str] = Field(..., description="涉及冲突的任务 ID 列表")
    agents_involved: list[str] = Field(default_factory=list)
    description: str = ""
    resolved: bool = False
    resolution_strategy: str = ""
    resolved_at: str = ""


class PriorityEvaluator:
    """多维度优先级评估器

    Priority = w1*urgency + w2*importance + w3*preference - w4*resource - w5*energy + w6*safety
    """

    def __init__(self):
        self.weights = {
            "urgency": 2.5,
            "importance": 2.0,
            "preference": 1.5,
            "resource": 1.0,
            "energy": 0.5,
            "safety": 3.0,
        }

    def set_weights(self, **kwargs):
        self.weights.update(kwargs)

    def evaluate(self, task: ArbitratedTask) -> float:
        importance_map = {
            TaskPriority.CRITICAL: 1.0,
            TaskPriority.HIGH: 0.8,
            TaskPriority.NORMAL: 0.5,
            TaskPriority.LOW: 0.3,
            TaskPriority.BACKGROUND: 0.1,
        }
        score = (
            self.weights["urgency"] * task.urgency
            + self.weights["importance"] * importance_map.get(task.importance, 0.5)
            + self.weights["preference"] * task.user_preference
            - self.weights["resource"] * min(1.0, task.resource_count / 10.0)
            - self.weights["energy"] * min(1.0, task.energy_cost_w / 1000.0)
            + self.weights["safety"] * (1.0 if task.safety_relevant else 0.0)
        )
        return max(0.0, min(10.0, score))

    def evaluate_batch(self, tasks: list[ArbitratedTask]) -> list[ArbitratedTask]:
        for t in tasks:
            t.priority_score = self.evaluate(t)
        tasks.sort(key=lambda x: x.priority_score, reverse=True)
        return tasks


evaluator = PriorityEvaluator()
