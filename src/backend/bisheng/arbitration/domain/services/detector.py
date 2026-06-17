"""Petri 网冲突检测器

检测结构冲突（同一个 Place 向多个 Transition 提供 Token）
检测资源冲突（多个 Task 竞争同一个 Agent/资源）
检测死锁（不可达的死标记）
"""

import uuid
from collections import defaultdict

from ..models.petri import PetriNet, ArcType
from ..models.task import ArbitratedTask, Conflict
from ....agent_model.domain.models.agent_type import ConflictType


class ConflictDetector:
    """Petri 网冲突检测引擎"""

    @staticmethod
    def detect_structural_conflicts(net: PetriNet) -> list[Conflict]:
        """检测结构冲突：一个 Place 连接到多个 Transition（令牌竞争）"""
        conflicts: list[Conflict] = []
        # place_id -> [transition_ids]
        place_consumers: dict[str, list[str]] = defaultdict(list)
        for arc in net.arcs:
            if arc.arc_type == ArcType.PLACE_TO_TRANSITION:
                place_consumers[arc.source].append(arc.target)

        for place_id, trans_ids in place_consumers.items():
            if len(trans_ids) > 1:
                place = net.places[place_id]
                if place.tokens < len(trans_ids):
                    conflicts.append(Conflict(
                        conflict_id=uuid.uuid4().hex[:12],
                        conflict_type=ConflictType.RESOURCE.value,
                        task_ids=trans_ids,
                        agents_involved=[place_id],
                        description=f"库所 {place.name} 令牌不足({place.tokens})，"
                                    f"无法同时满足 {len(trans_ids)} 个变迁",
                    ))
        return conflicts

    @staticmethod
    def detect_resource_conflicts(tasks: list[ArbitratedTask], agent_count: int) -> list[Conflict]:
        """检测资源冲突：多个任务竞争有限智能体"""
        conflicts: list[Conflict] = []
        if len(tasks) <= agent_count:
            return conflicts

        agent_assignments: dict[str, list[str]] = defaultdict(list)
        for task in tasks:
            if task.assigned_agent:
                agent_assignments[task.assigned_agent].append(task.task_id)
            elif task.candidate_agents:
                for agent_id in task.candidate_agents:
                    agent_assignments[agent_id].append(task.task_id)

        for agent_id, task_ids in agent_assignments.items():
            if len(task_ids) > 1:
                conflicts.append(Conflict(
                    conflict_id=uuid.uuid4().hex[:12],
                    conflict_type=ConflictType.RESOURCE.value,
                    task_ids=task_ids,
                    agents_involved=[agent_id],
                    description=f"智能体 {agent_id} 被 {len(task_ids)} 个任务竞争",
                ))
        return conflicts

    @staticmethod
    def detect_deadlocks(net: PetriNet, max_depth: int = 100) -> list[str]:
        """死锁检测：广度优先可达性分析，检查是否存在死标记"""
        deadlocked_transitions: list[str] = []

        # 快照当前标记
        marking_snapshot = {pid: p.tokens for pid, p in net.places.items()}

        # 检查是否有变迁可触发
        net.update_enabled_transitions()
        if any(t.enabled for t in net.transitions.values()):
            # 恢复
            for pid, tokens in marking_snapshot.items():
                if pid in net.places:
                    net.places[pid].tokens = tokens
            return deadlocked_transitions

        # 尝试从当前标记出发，计算可达标记
        reachable = ConflictDetector._compute_reachable(net, marking_snapshot, max_depth)
        net.update_enabled_transitions()

        for tid, trans in net.transitions.items():
            if not trans.enabled:
                # 检查是否有路径可达
                found = any(tid in marking.get("enabled", set()) for marking in reachable)
                if not found and trans.can_fire(net.places, net.arcs) is False:
                    deadlocked_transitions.append(tid)

        # 恢复
        for pid, tokens in marking_snapshot.items():
            if pid in net.places:
                net.places[pid].tokens = tokens
        net.update_enabled_transitions()
        return deadlocked_transitions

    @staticmethod
    def _compute_reachable(net: PetriNet, marking: dict[str, int],
                            max_depth: int) -> list[dict]:
        """计算可达标识集（BFS，有限深度）"""
        reachable: list[dict] = []
        visited: set[str] = set()
        queue: list[tuple[dict, int]] = [(marking.copy(), 0)]

        while queue and len(visited) < max_depth:
            current_marking, depth = queue.pop(0)
            key = str(sorted(current_marking.items()))
            if key in visited or depth >= max_depth:
                continue
            visited.add(key)

            # 记录当前状态下可触发的变迁
            enabled = set()
            for t in net.transitions.values():
                if ConflictDetector._can_fire_at(net, current_marking, t.id):
                    enabled.add(t.id)

            reachable.append({"marking": current_marking.copy(), "enabled": enabled, "depth": depth})

            # 尝试触发每个可触发的变迁
            for tid in enabled:
                new_marking = ConflictDetector._fire_at(net, current_marking, tid)
                if new_marking:
                    queue.append((new_marking, depth + 1))

        return reachable

    @staticmethod
    def _can_fire_at(net: PetriNet, marking: dict[str, int], t_id: str) -> bool:
        for arc in net.arcs:
            if arc.target == t_id and arc.arc_type == ArcType.PLACE_TO_TRANSITION:
                if marking.get(arc.source, 0) < arc.weight:
                    return False
        return True

    @staticmethod
    def _fire_at(net: PetriNet, marking: dict[str, int], t_id: str) -> dict[str, int] | None:
        new_marking = marking.copy()
        for arc in net.arcs:
            if arc.target == t_id and arc.arc_type == ArcType.PLACE_TO_TRANSITION:
                if new_marking.get(arc.source, 0) < arc.weight:
                    return None
                new_marking[arc.source] -= arc.weight
        for arc in net.arcs:
            if arc.source == t_id and arc.arc_type == ArcType.TRANSITION_TO_PLACE:
                new_marking[arc.target] = new_marking.get(arc.target, 0) + arc.weight
        return new_marking
