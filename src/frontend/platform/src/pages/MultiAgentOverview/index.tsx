import { useMultiAgentSession } from "@/pages/MultiAgentPage/session";
import {
  ArrowRight,
  Bot,
  BrainCircuit,
  CheckCircle2,
  GitBranch,
  Network,
  Play,
  RefreshCcw,
  Stethoscope,
  WifiOff,
  Zap,
} from "lucide-react";
import type { ReactNode } from "react";
import { useMemo } from "react";
import { Link } from "react-router-dom";

type DemoStep = {
  key: string;
  title: string;
  description: string;
  metricLabel: string;
  metricValue: string;
  status: string;
  route: string;
  routeLabel: string;
  icon: ReactNode;
  actionLabel: string;
  actionIcon: ReactNode;
  running: boolean;
  disabled: boolean;
  onAction: () => void;
};

export default function MultiAgentOverview() {
  const {
    state,
    loading,
    activeAction,
    recalculateMatching,
    runMeshAction,
    runArbitration,
    injectFault,
  } = useMultiAgentSession();

  const scenario = state?.scenario;
  const summary = state?.summary;
  const arbitration = scenario?.arbitration;
  const semanticNetwork = scenario?.semantic_network;
  const overview = scenario?.overview;
  const anyActionRunning = !!activeAction;

  const faultTarget = useMemo(() => {
    if (arbitration?.self_healing?.faulty_agent_id) return arbitration.self_healing.faulty_agent_id;
    const gatewayTask = arbitration?.tasks.find((task) => task.required_agents.includes("gateway-01") || task.resource === "gateway-01");
    return gatewayTask?.resource || "gateway-01";
  }, [arbitration]);

  const recentEvents = useMemo(() => (state?.events || []).slice(-6).reverse(), [state?.events]);

  const steps = useMemo<DemoStep[]>(() => {
    const weights = arbitration?.weights || {};
    return [
      {
        key: "capability",
        title: "1. 能力建模",
        description: "将跨品牌设备映射到统一能力向量空间，形成可比较的智能体画像。",
        metricLabel: "标准化覆盖",
        metricValue: `${overview?.standardization.coverage_rate || 0}%`,
        status: `${overview?.agents.length || 0} 个智能体 / ${overview?.dimensions.length || 0} 个展示维度`,
        route: "/multi-agent/capability",
        routeLabel: "查看能力矩阵",
        icon: <BrainCircuit className="h-5 w-5" />,
        actionLabel: "重算能力匹配",
        actionIcon: <RefreshCcw className={`h-4 w-4 ${activeAction === "matching.recalculate" ? "animate-spin" : ""}`} />,
        running: activeAction === "matching.recalculate",
        disabled: anyActionRunning,
        onAction: recalculateMatching,
      },
      {
        key: "semantic",
        title: "2. 语义协同",
        description: "通过语义 Mesh 发送高层意图，观察载荷压缩和端边链路变化。",
        metricLabel: "通信降低",
        metricValue: `${semanticNetwork?.communication.reduction_rate || 0}%`,
        status: `${semanticNetwork?.logs.length || 0} 条语义消息`,
        route: "/multi-agent/mesh",
        routeLabel: "查看 Mesh 拓扑",
        icon: <Network className="h-5 w-5" />,
        actionLabel: "发送语义广播",
        actionIcon: <Zap className={`h-4 w-4 ${activeAction === "mesh.semantic_broadcast" ? "animate-pulse" : ""}`} />,
        running: activeAction === "mesh.semantic_broadcast",
        disabled: anyActionRunning,
        onAction: () =>
          runMeshAction("semantic_broadcast", {
            source: "gateway-01",
            target: "light-01",
            intent: "场景激活",
            raw_bytes: 360,
            semantic_bytes: 76,
            latency_ms: 10,
          }),
      },
      {
        key: "offline",
        title: "3. 离线存活",
        description: "模拟外网断开，本地 SOP 接管关键安防、健康、照明和能耗任务。",
        metricLabel: "待同步队列",
        metricValue: `${summary?.pending_sync_count || 0}`,
        status: summary?.network_mode === "offline" ? "本地存活模式" : "在线协同模式",
        route: "/multi-agent/mesh",
        routeLabel: "查看同步队列",
        icon: <WifiOff className="h-5 w-5" />,
        actionLabel: "执行断网演练",
        actionIcon: <WifiOff className={`h-4 w-4 ${activeAction === "mesh.offline_drill" ? "animate-pulse" : ""}`} />,
        running: activeAction === "mesh.offline_drill",
        disabled: anyActionRunning,
        onAction: () => runMeshAction("offline_drill"),
      },
      {
        key: "arbitration",
        title: "4. Petri 仲裁",
        description: "按当前权重重跑冲突检测和任务选择，展示资源争用的可解释仲裁结果。",
        metricLabel: "已解决冲突",
        metricValue: `${arbitration?.conflicts.filter((conflict) => conflict.resolved).length || 0}/${arbitration?.conflicts.length || 0}`,
        status: `${arbitration?.decision.selected_task_ids.length || 0} 项任务选中执行`,
        route: "/multi-agent/arbitration",
        routeLabel: "查看 Petri 视图",
        icon: <GitBranch className="h-5 w-5" />,
        actionLabel: "启动仲裁",
        actionIcon: <Play className={`h-4 w-4 ${activeAction === "arbitration.simulate" ? "animate-pulse" : ""}`} />,
        running: activeAction === "arbitration.simulate",
        disabled: anyActionRunning,
        onAction: () => runArbitration(weights),
      },
      {
        key: "healing",
        title: "5. 故障自愈",
        description: "注入智能体故障，观察受影响任务的检查点迁移、降级执行和自愈事件。",
        metricLabel: "自愈耗时",
        metricValue: arbitration?.self_healing ? `${arbitration.self_healing.latency_ms}ms` : "-",
        status: arbitration?.self_healing?.result || `候选故障目标：${faultTarget}`,
        route: "/multi-agent/arbitration",
        routeLabel: "查看自愈结果",
        icon: <Stethoscope className="h-5 w-5" />,
        actionLabel: "故障注入 / 自愈",
        actionIcon: <Stethoscope className={`h-4 w-4 ${activeAction === "arbitration.fault_injection" ? "animate-pulse" : ""}`} />,
        running: activeAction === "arbitration.fault_injection",
        disabled: anyActionRunning,
        onAction: () => injectFault(faultTarget, weights),
      },
    ];
  }, [
    activeAction,
    anyActionRunning,
    arbitration,
    faultTarget,
    injectFault,
    overview,
    recalculateMatching,
    runArbitration,
    runMeshAction,
    semanticNetwork,
    summary,
  ]);

  if (loading || !scenario || !summary || !arbitration || !semanticNetwork || !overview) {
    return <div className="flex h-full items-center justify-center text-sm text-slate-500">加载仿真总览...</div>;
  }

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <section className="mb-5 overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="grid gap-5 p-5 xl:grid-cols-[1.05fr_0.95fr]">
          <div>
            <div className="mb-3 inline-flex items-center gap-2 rounded-full bg-orange-50 px-3 py-1 text-xs font-medium text-orange-700">
              <Bot className="h-3.5 w-3.5" />
              端到端仿真驾驶舱
            </div>
            <h2 className="text-xl font-semibold text-slate-950">多智能体协作演示链路</h2>
            <p className="mt-2 max-w-3xl text-sm leading-6 text-slate-600">
              从异构设备能力建模开始，串联语义 Mesh、离线存活、Petri 网仲裁和故障自愈，形成可直接用于验收讲解的仿真流程。
            </p>
            <div className="mt-5 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <OverviewMetric label="会话状态" value={summary.status} hint={`#${state.session.event_seq}`} />
              <OverviewMetric label="智能体覆盖" value={`${summary.agent_type_count}/${summary.required_agent_types} 类`} hint={`${summary.coverage_rate}%`} />
              <OverviewMetric label="语义压缩" value={`${summary.communication_reduction_rate}%`} hint={summary.communication_meets_target ? "达标" : "未达标"} />
              <OverviewMetric label="仲裁效率" value={`${summary.efficiency_improvement_rate}%`} hint={summary.efficiency_meets_target ? "达标" : "未达标"} />
            </div>
          </div>

          <div className="rounded-xl border border-slate-200 bg-slate-50 p-4">
            <div className="mb-3 flex items-center justify-between">
              <div>
                <h3 className="text-sm font-semibold text-slate-950">演示验收目标</h3>
                <p className="text-xs text-slate-500">当前会话实时状态</p>
              </div>
              <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${summary.network_mode === "offline" ? "bg-amber-50 text-amber-700" : "bg-emerald-50 text-emerald-700"}`}>
                {summary.network_mode === "offline" ? "离线存活" : "在线协同"}
              </span>
            </div>
            <div className="space-y-3">
              <TargetRow ok={summary.coverage_rate >= 100} label="覆盖 10 类标准智能体" value={`${summary.coverage_rate}%`} />
              <TargetRow ok={summary.communication_reduction_rate >= 30} label="语义通信降低不少于 30%" value={`${summary.communication_reduction_rate}%`} />
              <TargetRow ok={summary.efficiency_improvement_rate >= 10} label="仲裁效率提升不少于 10%" value={`${summary.efficiency_improvement_rate}%`} />
              <TargetRow ok={arbitration.conflicts.every((conflict) => conflict.resolved)} label="冲突事件可解释解决" value={`${arbitration.conflicts.length} 个`} />
              <TargetRow ok={!!arbitration.self_healing?.success} label="故障自愈可演示" value={arbitration.self_healing ? "已触发" : "待触发"} />
            </div>
          </div>
        </div>
      </section>

      <section className="mb-5 grid gap-4 xl:grid-cols-5">
        {steps.map((step, index) => (
          <StepCard key={step.key} step={step} index={index} />
        ))}
      </section>

      <div className="grid gap-5 xl:grid-cols-[1.25fr_0.75fr]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">演示链路状态</h2>
            <p className="text-sm text-slate-500">每一步都可以独立执行，也可以按顺序完成一次完整仿真。</p>
          </div>
          <div className="overflow-x-auto p-5">
            <div className="grid min-w-[900px] grid-cols-5 gap-3">
              {steps.map((step, index) => (
                <div key={step.key} className="relative rounded-xl border border-slate-200 bg-slate-50 p-4">
                  {index < steps.length - 1 && (
                    <ArrowRight className="absolute -right-4 top-1/2 z-10 h-5 w-5 -translate-y-1/2 text-slate-300" />
                  )}
                  <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-white text-primary shadow-sm">{step.icon}</div>
                  <div className="text-sm font-semibold text-slate-950">{step.title}</div>
                  <div className="mt-2 text-xs leading-5 text-slate-500">{step.status}</div>
                  <div className="mt-3 rounded-lg bg-white px-3 py-2">
                    <div className="text-xs text-slate-500">{step.metricLabel}</div>
                    <div className="mt-1 text-lg font-semibold text-slate-950">{step.metricValue}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">会话事件回放</h2>
            <p className="text-sm text-slate-500">展示最近的仿真动作和持久化事件序列。</p>
          </div>
          <div className="space-y-3 p-5">
            {recentEvents.length ? (
              recentEvents.map((event) => (
                <div key={event.event_id} className="rounded-lg border border-slate-200 p-3 text-sm transition-all hover:border-orange-200 hover:bg-orange-50/30">
                  <div className="flex items-center justify-between gap-3">
                    <span className="font-medium text-slate-900">{event.event_type}</span>
                    <span className="text-xs text-slate-500">#{event.event_seq}</span>
                  </div>
                  <div className="mt-1 truncate text-xs text-slate-500">{event.created_at || "local fallback"}</div>
                </div>
              ))
            ) : (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                执行任一演示动作后生成事件
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

function OverviewMetric({ label, value, hint }: { label: string; value: string; hint: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
      <div className="text-xs text-slate-500">{label}</div>
      <div className="mt-1 truncate text-lg font-semibold text-slate-950">{value}</div>
      <div className="mt-1 text-xs text-slate-400">{hint}</div>
    </div>
  );
}

function TargetRow({ ok, label, value }: { ok: boolean; label: string; value: string }) {
  return (
    <div className="flex items-center justify-between gap-3 rounded-lg bg-white px-3 py-2 text-sm">
      <div className="flex min-w-0 items-center gap-2">
        <CheckCircle2 className={`h-4 w-4 shrink-0 ${ok ? "text-emerald-600" : "text-slate-300"}`} />
        <span className="truncate text-slate-700">{label}</span>
      </div>
      <span className="shrink-0 text-xs font-medium text-slate-500">{value}</span>
    </div>
  );
}

function StepCard({ step, index }: { step: DemoStep; index: number }) {
  return (
    <article className="group flex min-h-[260px] flex-col rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-orange-200 hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-orange-50 text-primary transition-transform group-hover:scale-110">
          {step.icon}
        </div>
        <span className="rounded-full bg-slate-100 px-2.5 py-1 text-xs font-medium text-slate-500">Step {index + 1}</span>
      </div>
      <h3 className="mt-4 text-base font-semibold text-slate-950">{step.title}</h3>
      <p className="mt-2 flex-1 text-sm leading-6 text-slate-600">{step.description}</p>
      <div className="mt-4 rounded-lg bg-slate-50 p-3">
        <div className="text-xs text-slate-500">{step.metricLabel}</div>
        <div className="mt-1 text-xl font-semibold text-slate-950">{step.metricValue}</div>
        <div className="mt-1 line-clamp-2 text-xs text-slate-500">{step.status}</div>
      </div>
      <div className="mt-4 grid gap-2">
        <button
          className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-primary px-3 text-sm font-medium text-primary-foreground transition-all hover:bg-orange-600 disabled:cursor-not-allowed disabled:opacity-60"
          disabled={step.disabled}
          onClick={step.onAction}
        >
          {step.actionIcon}
          {step.running ? "执行中" : step.actionLabel}
        </button>
        <Link
          className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 transition-all hover:border-orange-200 hover:bg-orange-50 hover:text-primary"
          to={step.route}
        >
          {step.routeLabel}
          <ArrowRight className="h-4 w-4" />
        </Link>
      </div>
    </article>
  );
}
