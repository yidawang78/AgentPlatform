import time

from bisheng.agent_model.domain.models.agent_type import ResolutionStrategy
from bisheng.arbitration.domain.models.petri import Arc, ArcType, PetriNet, Place, Transition
from bisheng.arbitration.domain.models.task import (
    ArbitratedTask,
    Conflict,
    PriorityEvaluator,
    TaskPriority,
    TaskStatus,
)
from bisheng.arbitration.domain.services.arbiter import ConflictArbiter
from bisheng.arbitration.domain.services.detector import ConflictDetector
from bisheng.arbitration.domain.services.healer import FaultType, SelfHealingEngine
from bisheng.arbitration.domain.services.metrics import MetricsCollector


def _task(task_id: str, agent: str = "", **kwargs) -> ArbitratedTask:
    return ArbitratedTask(
        task_id=task_id,
        name=f"Task {task_id}",
        assigned_agent=agent,
        candidate_agents=kwargs.pop("candidate_agents", []),
        **kwargs,
    )


def test_petri_net_fires_transitions_and_exports_visual_elements():
    net = PetriNet()
    net.add_place(Place(id="p1", name="Agent", tokens=1, capacity=1))
    net.add_place(Place(id="p2", name="Done", tokens=0, capacity=0))
    net.add_transition(Transition(id="t1", name="Run"))
    net.add_arc(Arc(id="a1", source="p1", target="t1", arc_type=ArcType.PLACE_TO_TRANSITION))
    net.add_arc(Arc(id="a2", source="t1", target="p2", arc_type=ArcType.TRANSITION_TO_PLACE))

    net.update_enabled_transitions()
    assert net.transitions["t1"].enabled is True
    assert net.fire_transition("t1") is True
    assert net.get_current_marking() == {"p1": 0, "p2": 1}
    assert net.fire_transition("missing") is False
    assert net.fire_transition("t1") is False
    assert net.node_count() == 3
    assert {element["data"]["id"] for element in net.to_cytoscape()} == {"p1", "p2", "t1", "a1", "a2"}


def test_conflict_detector_finds_structural_resource_and_deadlock_conflicts():
    net = PetriNet()
    net.add_place(Place(id="agent_a", name="Agent A", tokens=1, capacity=1))
    net.add_transition(Transition(id="task_1", name="One"))
    net.add_transition(Transition(id="task_2", name="Two"))
    net.add_arc(Arc(id="a1", source="agent_a", target="task_1", arc_type=ArcType.PLACE_TO_TRANSITION))
    net.add_arc(Arc(id="a2", source="agent_a", target="task_2", arc_type=ArcType.PLACE_TO_TRANSITION))

    structural = ConflictDetector.detect_structural_conflicts(net)
    resource = ConflictDetector.detect_resource_conflicts(
        [_task("1", "agent_a"), _task("2", "agent_a"), _task("3", candidate_agents=["agent_b"])],
        agent_count=1,
    )
    deadlocks = ConflictDetector.detect_deadlocks(net)

    assert len(structural) == 1
    assert structural[0].agents_involved == ["agent_a"]
    assert len(resource) == 1
    assert set(resource[0].task_ids) == {"1", "2"}
    assert deadlocks == []


def test_priority_evaluator_scores_and_sorts_tasks():
    evaluator = PriorityEvaluator()
    evaluator.set_weights(urgency=3.0)
    low = _task("low", urgency=0.1, importance=TaskPriority.BACKGROUND, energy_cost_w=900)
    critical = _task("critical", urgency=1.0, importance=TaskPriority.CRITICAL, safety_relevant=True)

    sorted_tasks = evaluator.evaluate_batch([low, critical])

    assert critical.priority_score > low.priority_score
    assert sorted_tasks[0].task_id == "critical"
    assert 0 <= evaluator.evaluate(low) <= 10


def test_conflict_arbiter_schedules_and_resolves_resource_conflicts():
    tasks = [
        _task("high", "a1", urgency=1, importance=TaskPriority.CRITICAL, safety_relevant=True),
        _task("low", "a1", urgency=0.2, importance=TaskPriority.LOW, candidate_agents=["a1", "a2"]),
        _task("normal", "a1", urgency=0.4, importance=TaskPriority.NORMAL, candidate_agents=["a1"]),
    ]
    arbiter = ConflictArbiter()

    schedule, resolved = arbiter.arbitrate(tasks, ["a1", "a2"])

    assert len(resolved) >= 1
    assert any(conflict.resolved for conflict in resolved)
    assert {task.status for task in schedule} <= {TaskStatus.RUNNING, TaskStatus.PENDING, TaskStatus.DEGRADED}
    assert {task.assigned_agent for task in schedule if task.status == TaskStatus.RUNNING} <= {"a1", "a2"}


def test_conflict_arbiter_strategy_helpers_cover_resolution_paths():
    arbiter = ConflictArbiter()
    conflict = Conflict(conflict_id="c1", conflict_type="resource", task_ids=["a", "b"])
    task_map = {
        "a": _task("a", "agent-1", priority_score=8, urgency=1),
        "b": _task(
            "b",
            "agent-1",
            priority_score=2,
            candidate_agents=["agent-1", "agent-2"],
            required_capabilities={"precision": 0.9},
        ),
    }

    assert arbiter._apply_reordering(conflict, task_map) is True
    assert task_map["b"].urgency < 0.5
    assert arbiter._apply_substitution(conflict, task_map, ["agent-1", "agent-2"]) is True
    assert task_map["a"].assigned_agent == "agent-2" or task_map["b"].assigned_agent == "agent-2"
    assert arbiter._apply_delegation(conflict, task_map, ["agent-1", "agent-2"]) is True
    assert arbiter._apply_degradation(conflict, task_map) is True
    assert any(task.status == TaskStatus.DEGRADED for task in task_map.values())
    assert arbiter._apply_defer(conflict, task_map) is True
    assert ResolutionStrategy.DEFERRED_WAIT.value == "deferred_wait"


def test_self_healing_detects_isolates_and_migrates_failed_tasks():
    engine = SelfHealingEngine()
    engine.heartbeat_timeout_ms = 1
    engine.task_timeout_ms = 1
    engine.heartbeat("agent-1")
    time.sleep(0.002)
    running = _task(
        "t1",
        "agent-1",
        status=TaskStatus.RUNNING,
        checkpoint={"started_at": time.time() * 1000 - 10, "step": 2},
        required_capabilities={"precision": 0.8},
    )

    faults = engine.detect_faults(["agent-1"], [running])
    affected = engine.isolate_fault("agent-1", [running])
    events = engine.migrate_tasks(
        affected,
        ["agent-2", "agent-3"],
        {"agent-2": {"precision": 0.6}, "agent-3": {"precision": 0.95}},
    )

    assert (("agent-1", FaultType.HEARTBEAT_TIMEOUT) in faults)
    assert (("agent-1", FaultType.TASK_TIMEOUT) in faults)
    assert affected == [running]
    assert running.status == TaskStatus.RUNNING
    assert running.assigned_agent == "agent-3"
    assert events[0].success is True
    assert engine.heal("agent-3", [running], ["agent-4"])[0].assigned_agent == "agent-4"


def test_metrics_collector_reports_rates_and_comparison():
    collector = MetricsCollector()
    tasks = [
        _task("done", "agent-1", status=TaskStatus.SUCCESS),
        _task("degraded", "agent-2", status=TaskStatus.DEGRADED),
        _task("running", "agent-3", status=TaskStatus.RUNNING),
    ]
    collector.record_task_start("done")
    collector.record_task_end("done", TaskStatus.SUCCESS)
    collector.record_conflict(Conflict(conflict_id="c1", conflict_type="resource", task_ids=["done"]))
    collector.record_arbitration("c1", True)
    collector.record_healing("h1", False)

    snapshot = collector.collect(tasks, agent_count=4)
    baseline = collector.baseline_collect(tasks[:1], agent_count=1)
    comparison = collector.compare()

    assert snapshot.task_completion_rate == 2 / 3
    assert snapshot.conflict_rate == 1 / 3
    assert snapshot.arbitration_success_rate == 1.0
    assert snapshot.self_healing_success_rate == 0.0
    assert baseline.total_tasks == 1
    assert comparison["task_completion_rate"]["arbitrated"] == baseline.task_completion_rate

    collector.reset()
    assert collector.compare() != {}
