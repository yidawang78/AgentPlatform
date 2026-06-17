"""冲突仲裁器

5 级仲裁策略（按优先级降序）：
1. 时序重排（Temporal Reordering）
2. 资源替代（Resource Substitution）
3. 能力委派（Capability Delegation）
4. 降级执行（Degraded Execution）
5. 延迟等待（Deferred Wait）
"""

import time

from ..models.petri import Arc, ArcType, PetriNet, Place, Transition
from ..models.task import ArbitratedTask, Conflict, TaskStatus, PriorityEvaluator
from .detector import ConflictDetector
from ....agent_model.domain.models.agent_type import ResolutionStrategy


class ConflictArbiter:
    """分布式多目标冲突仲裁引擎"""

    def __init__(self, evaluator: PriorityEvaluator | None = None):
        self.evaluator = evaluator or PriorityEvaluator()
        self.detector = ConflictDetector()

    def arbitrate(self, tasks: list[ArbitratedTask], agents: list[str],
                  net: PetriNet | None = None) -> tuple[list[ArbitratedTask], list[Conflict]]:
        """完整仲裁流程

        Returns:
            (最终调度方案, 已解决的冲突列表)
        """
        # Step 1: 评估优先级
        tasks = self.evaluator.evaluate_batch(tasks)

        # Step 2: 构建 Petri 网（如未提供）
        if net is None:
            net = self.build_petri_net(tasks, agents)

        # Step 3: 检测冲突
        structural_conflicts = self.detector.detect_structural_conflicts(net)
        resource_conflicts = self.detector.detect_resource_conflicts(tasks, len(agents))
        all_conflicts = structural_conflicts + resource_conflicts

        if not all_conflicts:
            # 无冲突，直接按优先级调度
            return self._schedule(tasks, agents), []

        # Step 4: 按优先级排序冲突
        # 涉及高优先级任务的冲突先行处理
        resolved: list[Conflict] = []
        task_priority = {t.task_id: t.priority_score for t in tasks}

        all_conflicts.sort(
            key=lambda c: max(task_priority.get(tid, 0) for tid in c.task_ids),
            reverse=True,
        )

        for conflict in all_conflicts:
            strategy = self._select_strategy(conflict, tasks, agents)
            if self._apply_strategy(strategy, conflict, tasks, agents, net):
                conflict.resolved = True
                conflict.resolution_strategy = strategy.value
                conflict.resolved_at = time.strftime("%Y-%m-%dT%H:%M:%S")
                resolved.append(conflict)

        # Step 5: 最终调度
        final_schedule = self._schedule(tasks, agents)
        return final_schedule, resolved

    def build_petri_net(self, tasks: list[ArbitratedTask],
                        agents: list[str],
                        agent_labels: dict[str, str] | None = None) -> PetriNet:
        """将场景建模为 Petri 网"""
        net = PetriNet()
        if agent_labels is None:
            agent_labels = {}

        # 每个智能体作为资源库所
        for agent_id in agents:
            label = agent_labels.get(agent_id, agent_id)
            net.add_place(Place(id=f"agent_{agent_id}", name=label,
                                tokens=1, capacity=1))

        # 每个任务作为变迁
        for i, task in enumerate(tasks):
            t = Transition(id=f"task_{task.task_id}", name=task.name,
                           priority=task.priority_score)
            net.add_transition(t)

            # 任务需要的智能体 → 从对应 Place 连到 Transition
            if task.assigned_agent:
                net.add_arc(Arc(id=f"arc_a2t_{i}", source=f"agent_{task.assigned_agent}",
                                target=f"task_{task.task_id}", arc_type=ArcType.PLACE_TO_TRANSITION))
            # 任务完成后释放智能体 → 从 Transition 连回 Place
            if task.assigned_agent:
                net.add_arc(Arc(id=f"arc_t2a_{i}", source=f"task_{task.task_id}",
                                target=f"agent_{task.assigned_agent}",
                                arc_type=ArcType.TRANSITION_TO_PLACE))

        net.update_enabled_transitions()
        return net

    def _select_strategy(self, conflict: Conflict, tasks: list[ArbitratedTask],
                         agents: list[str]) -> ResolutionStrategy:
        task_map = {t.task_id: t for t in tasks}
        involved = [task_map[tid] for tid in conflict.task_ids if tid in task_map]

        # 如果存在可用的替代资源 → 资源替代
        if len(involved) < len(agents):
            return ResolutionStrategy.RESOURCE_SUBSTITUTION

        # 如果存在有空闲能力相近的智能体 → 能力委派
        if any(len(t.candidate_agents) > 1 for t in involved):
            return ResolutionStrategy.CAPABILITY_DELEGATION

        # 如果任务对精度要求可以降低 → 降级执行
        if any(t.priority_score < 5 for t in involved):
            return ResolutionStrategy.DEGRADED_EXECUTION

        # 如果所有任务优先级差距大 → 时序重排
        priorities = [t.priority_score for t in involved]
        if max(priorities) - min(priorities) > 3:
            return ResolutionStrategy.TEMPORAL_REORDERING

        # 最后选择延迟等待
        return ResolutionStrategy.DEFERRED_WAIT

    def _apply_strategy(self, strategy: ResolutionStrategy, conflict: Conflict,
                        tasks: list[ArbitratedTask], agents: list[str],
                        net: PetriNet) -> bool:
        task_map = {t.task_id: t for t in tasks}

        if strategy == ResolutionStrategy.TEMPORAL_REORDERING:
            return self._apply_reordering(conflict, task_map)
        elif strategy == ResolutionStrategy.RESOURCE_SUBSTITUTION:
            return self._apply_substitution(conflict, task_map, agents)
        elif strategy == ResolutionStrategy.CAPABILITY_DELEGATION:
            return self._apply_delegation(conflict, task_map, agents)
        elif strategy == ResolutionStrategy.DEGRADED_EXECUTION:
            return self._apply_degradation(conflict, task_map)
        elif strategy == ResolutionStrategy.DEFERRED_WAIT:
            return self._apply_defer(conflict, task_map)
        return False

    def _apply_reordering(self, conflict: Conflict,
                          task_map: dict[str, ArbitratedTask]) -> bool:
        """按优先级重新排序冲突任务"""
        involved = sorted(
            [task_map[tid] for tid in conflict.task_ids if tid in task_map],
            key=lambda t: t.priority_score, reverse=True)
        for i, task in enumerate(involved):
            task.urgency -= i * 0.1  # 后续任务降低紧迫度
        return True

    def _apply_substitution(self, conflict: Conflict,
                            task_map: dict[str, ArbitratedTask],
                            agents: list[str]) -> bool:
        """将低优先级任务分配给不同的空闲智能体"""
        involved = sorted(
            [task_map[tid] for tid in conflict.task_ids if tid in task_map],
            key=lambda t: t.priority_score)
        used_agents = {t.assigned_agent for t in involved if t.assigned_agent}
        free_agents = [a for a in agents if a not in used_agents]

        if free_agents and len(involved) > 1:
            lowest = involved[-1]
            lowest.assigned_agent = free_agents[0]
            return True
        return False

    def _apply_delegation(self, conflict: Conflict,
                          task_map: dict[str, ArbitratedTask],
                          agents: list[str]) -> bool:
        """将任务委派给候选列表中的替代智能体"""
        involved = [task_map[tid] for tid in conflict.task_ids if tid in task_map]
        for task in sorted(involved, key=lambda t: t.priority_score):
            if len(task.candidate_agents) > 1:
                current = task.assigned_agent
                alternatives = [a for a in task.candidate_agents if a != current]
                if alternatives:
                    task.assigned_agent = alternatives[0]
                    return True
        return False

    def _apply_degradation(self, conflict: Conflict,
                           task_map: dict[str, ArbitratedTask]) -> bool:
        """降级执行低优先级任务"""
        involved = sorted(
            [task_map[tid] for tid in conflict.task_ids if tid in task_map],
            key=lambda t: t.priority_score)
        if involved:
            lowest = involved[0]
            lowest.status = TaskStatus.DEGRADED
            if lowest.required_capabilities:
                for key in lowest.required_capabilities:
                    lowest.required_capabilities[key] *= 0.8  # 放宽 20%
            return True
        return False

    def _apply_defer(self, conflict: Conflict,
                     task_map: dict[str, ArbitratedTask]) -> bool:
        """延迟最低优先级任务"""
        involved = sorted(
            [task_map[tid] for tid in conflict.task_ids if tid in task_map],
            key=lambda t: t.priority_score)
        if involved:
            lowest = involved[0]
            lowest.status = TaskStatus.PENDING
            # 降低 urgency，下次评估时排后
            lowest.urgency = max(0.0, lowest.urgency - 0.3)
            return True
        return False

    def _schedule(self, tasks: list[ArbitratedTask],
                  agents: list[str]) -> list[ArbitratedTask]:
        """生成最终调度方案"""
        assigned = set()
        for task in sorted(tasks, key=lambda t: t.priority_score, reverse=True):
            if task.assigned_agent and task.assigned_agent not in assigned:
                task.status = TaskStatus.RUNNING
                assigned.add(task.assigned_agent)
            elif task.candidate_agents:
                for agent_id in task.candidate_agents:
                    if agent_id not in assigned:
                        task.assigned_agent = agent_id
                        task.status = TaskStatus.RUNNING
                        assigned.add(agent_id)
                        break
                else:
                    task.status = TaskStatus.PENDING
            else:
                task.status = TaskStatus.PENDING
        return tasks
