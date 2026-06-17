import { ArbitrationResult } from "@/controllers/API/multiAgent";
import { useMultiAgentSession } from "@/pages/MultiAgentPage/session";
import { Activity, AlertTriangle, GitBranch, Play, Save, ShieldAlert, SlidersHorizontal, Stethoscope, Zap } from "lucide-react";
import type { ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";
import { useTranslation } from "react-i18next";

type WeightMap = Record<string, number>;

export default function ArbitrationMonitor() {
  const { t } = useTranslation();
  const { state, loading, activeAction, runArbitration, injectFault } = useMultiAgentSession();
  const arbitration = state?.scenario.arbitration;
  const [weights, setWeights] = useState<WeightMap>({});
  const [faultTarget, setFaultTarget] = useState("gateway-01");
  const [panelOpen, setPanelOpen] = useState(true);

  useEffect(() => {
    if (arbitration?.weights) {
      setWeights(arbitration.weights);
    }
  }, [arbitration?.weights]);

  const selectedTaskIds = useMemo(() => new Set(arbitration?.decision.selected_task_ids || []), [arbitration]);
  const faultCandidates = useMemo(() => {
    const candidates = new Set<string>();
    arbitration?.tasks.forEach((task) => {
      candidates.add(task.resource);
      task.required_agents.forEach((agent) => candidates.add(agent));
    });
    return Array.from(candidates).filter(Boolean);
  }, [arbitration]);
  const arbitrationEvents = useMemo(
    () => (state?.events || []).filter((event) => event.event_type.startsWith("arbitration.")).slice(-6).reverse(),
    [state],
  );

  if (loading || !arbitration) {
    return <div className="flex h-full items-center justify-center text-sm text-slate-500">{t("arbitrationMonitor.loading") ?? "加载仲裁监控..."}</div>;
  }

  const running = activeAction === "arbitration.simulate";
  const healing = activeAction === "arbitration.fault_injection";
  const normalizedWeightTotal = Object.values(weights).reduce((sum, value) => sum + Number(value || 0), 0);

  const setWeight = (key: string, nextValue: number) => {
    setWeights((current) => ({ ...current, [key]: nextValue }));
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mb-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Metric icon={<ShieldAlert className="h-5 w-5" />} label="冲突事件" value={arbitration.conflicts.length} unit="个" />
        <Metric icon={<Zap className="h-5 w-5" />} label="效率提升" value={arbitration.efficiency.improvement_rate} unit="%" target=">=10%" ok={arbitration.efficiency.improvement_rate >= 10} />
        <Metric icon={<Activity className="h-5 w-5" />} label="候选任务" value={arbitration.tasks.length} unit="项" />
        <Metric icon={<GitBranch className="h-5 w-5" />} label="Petri 节点" value={arbitration.petri_net.nodes.length} unit="个" />
      </div>

      <div className="mb-5 grid gap-5 xl:grid-cols-[0.95fr_1.05fr]">
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:shadow-md sm:p-5">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-950">分布式仲裁仿真控制</h2>
              <p className="mt-1 text-sm text-slate-500">按当前权重重跑 Petri 冲突检测、任务仲裁和自愈流程。</p>
            </div>
            <button
              className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground transition-all duration-200 hover:-translate-y-0.5 hover:bg-orange-600 hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-60"
              disabled={!!activeAction}
              onClick={() => runArbitration(weights)}
            >
              <Play className={`h-4 w-4 ${running ? "animate-pulse" : ""}`} />
              {running ? "仿真中" : "启动仿真"}
            </button>
          </div>

          <div className="mt-4 grid gap-3 sm:grid-cols-2">
            <label className="block">
              <span className="mb-1 block text-xs font-medium text-slate-500">故障目标</span>
              <select
                className="h-10 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 text-sm text-slate-700 outline-none transition-all focus:border-orange-300 focus:bg-white focus:shadow-sm"
                value={faultTarget}
                onChange={(event) => setFaultTarget(event.target.value)}
              >
                {faultCandidates.map((agent) => <option key={agent} value={agent}>{agent}</option>)}
              </select>
            </label>
            <button
              className="mt-5 inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-orange-200 bg-orange-50 px-4 text-sm font-medium text-orange-700 transition-all duration-200 hover:-translate-y-0.5 hover:bg-orange-100 hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-60 sm:mt-6"
              disabled={!!activeAction}
              onClick={() => injectFault(faultTarget, weights)}
            >
              <Stethoscope className={`h-4 w-4 ${healing ? "animate-pulse" : ""}`} />
              {healing ? "自愈中" : "故障注入 / 自愈"}
            </button>
          </div>

          {arbitration.self_healing && (
            <div className="mt-4 rounded-xl border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-900">
              <div className="font-semibold">自愈结果：{arbitration.self_healing.success ? "成功" : "失败"}</div>
              <div className="mt-1 leading-6">{arbitration.self_healing.result}</div>
              <div className="mt-2 text-xs text-emerald-700">
                策略 {arbitration.self_healing.strategy} · {arbitration.self_healing.latency_ms}ms · 影响 {arbitration.self_healing.affected_tasks.length} 项任务
              </div>
            </div>
          )}
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <button
            className="flex w-full items-center justify-between border-b border-slate-100 px-5 py-4 text-left transition-colors hover:bg-slate-50"
            onClick={() => setPanelOpen((open) => !open)}
          >
            <div>
              <h2 className="text-base font-semibold text-slate-950">多目标权重滑块</h2>
              <p className="text-sm text-slate-500">拖动滑块后保存，自动重跑仲裁。</p>
            </div>
            <SlidersHorizontal className={`h-5 w-5 text-primary transition-transform duration-200 ${panelOpen ? "rotate-0" : "-rotate-90"}`} />
          </button>
          <div className={`grid transition-all duration-300 ${panelOpen ? "grid-rows-[1fr]" : "grid-rows-[0fr]"}`}>
            <div className="overflow-hidden">
              <div className="space-y-4 p-5">
                {Object.entries(weights).map(([key, value]) => (
                  <div key={key} className="rounded-lg border border-slate-100 bg-slate-50 p-3 transition-all hover:border-orange-200 hover:bg-white hover:shadow-sm">
                    <div className="mb-2 flex justify-between text-sm">
                      <span className="font-medium text-slate-700">{key}</span>
                      <span className="text-slate-500">{Math.round(value * 100)}%</span>
                    </div>
                    <input
                      type="range"
                      min="0"
                      max="60"
                      step="1"
                      value={Math.round(value * 100)}
                      onChange={(event) => setWeight(key, Number(event.target.value) / 100)}
                      className="h-2 w-full cursor-pointer accent-orange-500"
                    />
                  </div>
                ))}
                <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
                  <span className="text-xs text-slate-500">当前权重合计 {Math.round(normalizedWeightTotal * 100)}%，服务端按策略解释。</span>
                  <button
                    className="inline-flex h-10 items-center justify-center gap-2 rounded-lg border border-orange-200 px-4 text-sm font-medium text-primary transition-all duration-200 hover:-translate-y-0.5 hover:bg-orange-50 hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-60"
                    disabled={!!activeAction}
                    onClick={() => runArbitration(weights)}
                  >
                    <Save className="h-4 w-4" />
                    保存并重跑
                  </button>
                </div>
              </div>
            </div>
          </div>
        </section>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1fr_1fr]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">Petri 网冲突检测视图</h2>
            <p className="text-sm text-slate-500">Place / Transition / Conflict 简化视图。</p>
          </div>
          <div className="p-5">
            <PetriGraph arbitration={arbitration} />
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">冲突解决策略</h2>
            <p className="text-sm text-slate-500">多维优先级和 Petri 冲突检测后的仲裁结果。</p>
          </div>
          <div className="space-y-3 p-5">
            {arbitration.conflicts.map((conflict) => (
              <div key={conflict.conflict_id || conflict.id} className="rounded-xl border border-slate-200 p-4 transition-all hover:-translate-y-0.5 hover:border-orange-200 hover:bg-orange-50/30">
                <div className="flex items-start justify-between gap-3">
                  <div>
                    <div className="font-medium text-slate-950">{conflict.conflict_type || conflict.type || "冲突"}</div>
                    <div className="mt-1 text-sm leading-6 text-slate-600">{conflict.description}</div>
                  </div>
                  <span className={`shrink-0 rounded-full px-2.5 py-1 text-xs font-medium ${conflict.resolved ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700"}`}>
                    {conflict.resolved ? "已解决" : "待仲裁"}
                  </span>
                </div>
                <div className="mt-3 flex flex-wrap gap-2 text-xs">
                  <span className="rounded bg-slate-100 px-2 py-1 text-slate-600">任务 {conflict.task_ids.join(", ")}</span>
                  <span className="rounded bg-orange-50 px-2 py-1 text-orange-700">策略 {conflict.resolution_strategy || "priority_reorder"}</span>
                </div>
              </div>
            ))}
          </div>
        </section>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">任务队列与仲裁结果</h2>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[900px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">任务</th>
                  <th className="px-5 py-3">资源</th>
                  <th className="px-5 py-3">时间窗</th>
                  <th className="px-5 py-3">目标</th>
                  <th className="px-5 py-3">优先级</th>
                  <th className="px-5 py-3">状态</th>
                  <th className="px-5 py-3">仲裁结果</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {arbitration.tasks.map((task) => (
                  <tr key={task.id} className="transition-colors hover:bg-orange-50/40">
                    <td className="px-5 py-4 font-medium text-slate-950">{task.name}</td>
                    <td className="px-5 py-4 text-slate-700">{task.resource}</td>
                    <td className="px-5 py-4 text-slate-700">{task.time_window}</td>
                    <td className="px-5 py-4 text-slate-700">{task.goal}</td>
                    <td className="px-5 py-4">
                      <div className="flex items-center gap-2">
                        <span className="w-8 font-semibold text-slate-900">{task.score_percent}</span>
                        <div className="h-2 w-24 rounded-full bg-slate-100">
                          <div className="h-2 rounded-full bg-primary transition-all duration-500" style={{ width: `${task.score_percent}%` }} />
                        </div>
                      </div>
                    </td>
                    <td className="px-5 py-4 text-slate-700">{task.status || "等待中"}</td>
                    <td className="px-5 py-4">
                      <span className={`rounded-full px-2.5 py-1 text-xs font-medium ${selectedTaskIds.has(task.id) ? "bg-orange-50 text-orange-600" : "bg-slate-100 text-slate-600"}`}>
                        {selectedTaskIds.has(task.id) ? "选中执行" : "等待/让步"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">仲裁事件回放</h2>
            <p className="text-sm text-slate-500">仿真、自愈和故障注入审计。</p>
          </div>
          <div className="space-y-3 p-5">
            {arbitrationEvents.length ? arbitrationEvents.map((event) => (
              <div key={event.event_id} className="rounded-lg border border-slate-200 p-3 text-sm transition-all hover:border-orange-200 hover:bg-orange-50/30">
                <div className="flex items-center justify-between gap-3">
                  <span className="font-medium text-slate-900">{event.event_type}</span>
                  <span className="text-xs text-slate-500">#{event.event_seq}</span>
                </div>
                <div className="mt-1 text-xs text-slate-500">效率提升 {String(event.result.improvement_rate || arbitration.efficiency.improvement_rate)}%</div>
              </div>
            )) : (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                点击“启动仿真”生成仲裁事件
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

function Metric({ icon, label, value, unit, target, ok }: { icon: ReactNode; label: string; value: number | string; unit: string; target?: string; ok?: boolean }) {
  return (
    <div className="group rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-orange-200 hover:shadow-md">
      <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-orange-50 text-primary transition-transform duration-200 group-hover:scale-110">{icon}</div>
      <div className="text-sm text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-slate-950">
        {value}<span className="ml-1 text-sm font-normal text-slate-500">{unit}</span>
      </div>
      {target && <div className={`mt-2 text-xs ${ok ? "text-emerald-600" : "text-amber-600"}`}>{target}</div>}
    </div>
  );
}

function PetriGraph({ arbitration }: { arbitration: ArbitrationResult }) {
  const selectedTaskIds = new Set(arbitration.decision.selected_task_ids);
  const nodes = arbitration.petri_net.nodes.slice(0, 11);
  return (
    <svg viewBox="0 0 640 260" className="h-72 w-full rounded-xl border border-slate-200 bg-white">
      <line x1="42" y1="125" x2="585" y2="125" stroke="#cbd5e1" strokeWidth="2" />
      {nodes.map((node, index) => {
        const x = 44 + index * 54;
        const selected = node.status === "selected" || Array.from(selectedTaskIds).some((taskId) => node.id.includes(taskId));
        const conflict = node.kind === "conflict";
        return (
          <g key={node.id} className="transition-opacity hover:opacity-80">
            {node.kind === "transition" ? (
              <rect x={x - 10} y={94} width="20" height="62" rx="4" fill={selected ? "hsl(var(--primary))" : "#475569"} className="transition-all duration-200" />
            ) : (
              <circle cx={x} cy={125} r={conflict ? 18 : 15} fill={conflict ? "#f59e0b" : selected ? "hsl(var(--primary))" : "#e2e8f0"} stroke="#334155" strokeWidth="1.5" className="transition-all duration-200" />
            )}
            {conflict && <AlertTriangle x={x - 8} y={117} width="16" height="16" color="#fff7ed" />}
            <text x={x} y={188} textAnchor="middle" fontSize="11" fill="#475569">
              {(node.label || node.id).slice(0, 8)}
            </text>
            <text x={x} y={205} textAnchor="middle" fontSize="9" fill={selected || conflict ? "hsl(var(--primary))" : "#94a3b8"}>
              {node.status || "idle"}
            </text>
          </g>
        );
      })}
    </svg>
  );
}
