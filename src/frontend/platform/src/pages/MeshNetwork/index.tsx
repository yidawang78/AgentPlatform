import { MeshSimulationAction } from "@/controllers/API/multiAgent";
import { useMultiAgentSession } from "@/pages/MultiAgentPage/session";
import { Activity, CloudUpload, Network, RadioTower, Router, Send, ShieldCheck, Wifi, WifiOff } from "lucide-react";
import type { ReactNode } from "react";
import { useMemo, useState } from "react";
import { useTranslation } from "react-i18next";

const ACTIONS: Array<{ key: MeshSimulationAction; label: string; icon: ReactNode; desc: string }> = [
  { key: "discover", label: "发现节点", icon: <Router className="h-4 w-4" />, desc: "刷新局域网络节点状态" },
  { key: "semantic_broadcast", label: "语义广播", icon: <Send className="h-4 w-4" />, desc: "发送高级语义消息" },
  { key: "offline_drill", label: "断网演练", icon: <WifiOff className="h-4 w-4" />, desc: "切换本地存活模式" },
  { key: "recover_sync", label: "恢复同步", icon: <CloudUpload className="h-4 w-4" />, desc: "同步离线队列" },
];

export default function MeshNetwork() {
  const { t } = useTranslation();
  const { state, loading, activeAction, runMeshAction } = useMultiAgentSession();
  const [source, setSource] = useState("gateway-01");
  const [target, setTarget] = useState("light-01");
  const [intent, setIntent] = useState("场景激活");
  const [hoveredNode, setHoveredNode] = useState<string | null>(null);
  const [selectedNode, setSelectedNode] = useState<string | null>(null);

  const scenario = state?.scenario;
  const semanticNetwork = scenario?.semantic_network;

  const nodeOptions = useMemo(() => semanticNetwork?.nodes || [], [semanticNetwork]);
  const activeNodeId = hoveredNode || selectedNode;
  const activeNode = useMemo(
    () => semanticNetwork?.nodes.find((node) => node.id === activeNodeId) || semanticNetwork?.nodes.find((node) => node.id === selectedNode),
    [activeNodeId, semanticNetwork, selectedNode],
  );

  const meshEvents = useMemo(
    () => (state?.events || []).filter((event) => event.event_type.startsWith("mesh.")).slice(-6).reverse(),
    [state],
  );

  if (loading || !semanticNetwork) {
    return <div className="flex h-full items-center justify-center text-sm text-slate-500">{t("meshNetwork.loading") ?? "加载 Mesh 拓扑..."}</div>;
  }

  const pendingSync = Number((semanticNetwork.local_survival as Record<string, unknown>).pending_sync_count || 0);
  const networkMode = state?.session.network_mode || "online";

  const executeAction = (action: MeshSimulationAction) => {
    const payload =
      action === "semantic_broadcast"
        ? { source, target, intent, raw_bytes: 360, semantic_bytes: 76, latency_ms: 10 }
        : {};
    runMeshAction(action, payload);
  };

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mb-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Metric icon={<Network className="h-5 w-5" />} label="发现节点" value={semanticNetwork.nodes.length} unit="个" />
        <Metric icon={<RadioTower className="h-5 w-5" />} label="语义链路" value={semanticNetwork.edges.length} unit="条" />
        <Metric icon={<Activity className="h-5 w-5" />} label="通信降低" value={semanticNetwork.communication.reduction_rate} unit="%" target=">=30%" ok={semanticNetwork.communication.reduction_rate >= 30} />
        <Metric icon={networkMode === "offline" ? <WifiOff className="h-5 w-5" /> : <Wifi className="h-5 w-5" />} label="网络模式" value={networkMode === "offline" ? "离线" : "在线"} unit="" />
      </div>

      <div className="mb-5 grid gap-5 xl:grid-cols-[1fr_1fr]">
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:shadow-md sm:p-5">
          <div className="flex flex-col gap-3 lg:flex-row lg:items-start lg:justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-950">语义 Mesh 仿真控制</h2>
              <p className="mt-1 text-sm text-slate-500">终端只交换本地理解后的高级语义信息，动作会写入会话事件。</p>
            </div>
            <span className={`rounded-full px-3 py-1 text-xs font-medium ${networkMode === "offline" ? "bg-amber-50 text-amber-700" : "bg-emerald-50 text-emerald-700"}`}>
              {networkMode === "offline" ? "本地存活" : "在线协同"}
            </span>
          </div>
          <div className="mt-4 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            {ACTIONS.map((item) => {
              const running = activeAction === `mesh.${item.key}`;
              return (
                <button
                  key={item.key}
                  className="group rounded-xl border border-slate-200 bg-slate-50 p-3 text-left transition-all duration-200 hover:-translate-y-1 hover:border-orange-200 hover:bg-white hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-60"
                  disabled={!!activeAction}
                  onClick={() => executeAction(item.key)}
                >
                  <div className="flex items-center justify-between gap-2">
                    <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-orange-50 text-primary transition-transform group-hover:scale-110">
                      <span className={running ? "animate-pulse" : ""}>{item.icon}</span>
                    </span>
                    <span className="text-xs text-slate-400">{running ? "执行中" : "闭环动作"}</span>
                  </div>
                  <div className="mt-3 font-medium text-slate-950">{item.label}</div>
                  <div className="mt-1 text-xs text-slate-500">{item.desc}</div>
                </button>
              );
            })}
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:shadow-md sm:p-5">
          <h2 className="text-base font-semibold text-slate-950">语义广播参数</h2>
          <p className="mt-1 text-sm text-slate-500">调整源、目标和意图后点击“语义广播”。</p>
          <div className="mt-4 grid gap-3 md:grid-cols-3">
            <SelectField label="源节点" value={source} onChange={setSource}>
              {nodeOptions.map((node) => <option key={node.id} value={node.id}>{node.label}</option>)}
            </SelectField>
            <SelectField label="目标节点" value={target} onChange={setTarget}>
              {nodeOptions.map((node) => <option key={node.id} value={node.id}>{node.label}</option>)}
            </SelectField>
            <SelectField label="语义意图" value={intent} onChange={setIntent}>
              {["场景激活", "安防告警", "舒适调节", "能耗限制", "健康通知", "恢复同步"].map((item) => <option key={item} value={item}>{item}</option>)}
            </SelectField>
          </div>
          <div className="mt-4 rounded-lg bg-slate-50 p-3 text-sm text-slate-600">
            预计载荷 360B → 76B，当前累计降低 {semanticNetwork.communication.reduction_rate}%。
          </div>
        </section>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.25fr_0.75fr]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
            <div>
              <h2 className="text-base font-semibold text-slate-950">语义 Mesh 拓扑</h2>
              <p className="text-sm text-slate-500">悬停或点击节点查看局部状态，链路代表语义关系。</p>
            </div>
            <span className="rounded-full bg-orange-50 px-3 py-1 text-xs font-medium text-orange-700">
              同步队列 {pendingSync} 条
            </span>
          </div>
          <div className="p-5">
            <svg viewBox="0 0 500 300" className="h-[420px] w-full rounded-xl border border-slate-200 bg-slate-950 shadow-inner">
              <defs>
                <filter id="nodeGlow" x="-50%" y="-50%" width="200%" height="200%">
                  <feGaussianBlur stdDeviation="3" result="coloredBlur" />
                  <feMerge>
                    <feMergeNode in="coloredBlur" />
                    <feMergeNode in="SourceGraphic" />
                  </feMerge>
                </filter>
              </defs>
              {semanticNetwork.edges.map((edge) => {
                const edgeSource = semanticNetwork.nodes.find((node) => node.id === edge.source);
                const edgeTarget = semanticNetwork.nodes.find((node) => node.id === edge.target);
                if (!edgeSource || !edgeTarget) return null;
                const active = activeNodeId && [edge.source, edge.target].includes(activeNodeId);
                return (
                  <g key={`${edge.source}-${edge.target}`} className="transition-opacity duration-200">
                    <line
                      x1={edgeSource.x}
                      y1={edgeSource.y}
                      x2={edgeTarget.x}
                      y2={edgeTarget.y}
                      stroke={active ? "hsl(var(--primary))" : "#64748b"}
                      strokeWidth={active ? 2.5 : 1.5}
                      strokeDasharray="6 8"
                      className={active ? "animate-pulse" : ""}
                    />
                    <text x={(edgeSource.x + edgeTarget.x) / 2} y={(edgeSource.y + edgeTarget.y) / 2 - 4} textAnchor="middle" fontSize="10" fill={active ? "hsl(var(--primary) / 0.65)" : "#cbd5e1"}>
                      {edge.semantic}
                    </text>
                  </g>
                );
              })}
              {semanticNetwork.nodes.map((node) => {
                const active = activeNodeId === node.id;
                const offline = node.status.includes("离线");
                const gateway = node.type === "网关";
                return (
                  <g
                    key={node.id}
                    className="cursor-pointer"
                    onMouseEnter={() => setHoveredNode(node.id)}
                    onMouseLeave={() => setHoveredNode(null)}
                    onClick={() => setSelectedNode(node.id)}
                  >
                    <circle
                      cx={node.x}
                      cy={node.y}
                      r={active ? (gateway ? 23 : 19) : gateway ? 19 : 15}
                      fill={offline ? "#f59e0b" : gateway ? "hsl(var(--primary))" : "#38bdf8"}
                      stroke={active ? "hsl(var(--primary) / 0.55)" : "#e2e8f0"}
                      strokeWidth={active ? 3 : 2}
                      filter={active ? "url(#nodeGlow)" : undefined}
                      className="transition-all duration-200"
                    />
                    <text x={node.x} y={node.y + 36} textAnchor="middle" fontSize="12" fill="#f8fafc">{node.label}</text>
                    <text x={node.x} y={node.y + 51} textAnchor="middle" fontSize="10" fill={offline ? "#fbbf24" : "#94a3b8"}>{node.status}</text>
                  </g>
                );
              })}
            </svg>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">本地存活与同步队列</h2>
            <p className="text-sm text-slate-500">断网后关键语义任务进入本地执行和恢复同步流程。</p>
          </div>
          <div className="space-y-4 p-5">
            <div className="rounded-xl border border-orange-200 bg-orange-50 p-4 text-sm leading-6 text-orange-900 transition-all hover:shadow-sm">
              <ShieldCheck className="mb-2 h-5 w-5 text-orange-600" />
              {semanticNetwork.local_survival.description}
            </div>
            {activeNode && (
              <div className="rounded-xl border border-slate-200 p-4">
                <div className="text-sm text-slate-500">当前节点</div>
                <div className="mt-1 text-lg font-semibold text-slate-950">{activeNode.label}</div>
                <div className="mt-2 flex items-center gap-2 text-sm text-slate-600">
                  <span className="rounded-full bg-slate-100 px-2 py-1 text-xs">{activeNode.type}</span>
                  <span className="rounded-full bg-orange-50 px-2 py-1 text-xs text-orange-700">{activeNode.status}</span>
                </div>
              </div>
            )}
            <div>
              <h3 className="mb-2 text-sm font-semibold text-slate-950">跨层级协同</h3>
              <div className="space-y-2">
                {semanticNetwork.local_survival.cross_level_collaboration.map((item) => (
                  <div key={item} className="rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-700 transition-all hover:-translate-y-0.5 hover:border-orange-200 hover:bg-orange-50/40">{item}</div>
                ))}
              </div>
            </div>
            <div>
              <h3 className="mb-2 text-sm font-semibold text-slate-950">恢复同步队列</h3>
              <div className="space-y-2">
                {pendingSync ? Array.from({ length: pendingSync }).map((_, index) => (
                  <div key={index} className="flex items-center justify-between rounded-lg bg-slate-50 px-3 py-2 text-sm text-slate-700">
                    <span>offline-event-{index + 1}</span>
                    <span className="text-xs text-amber-600">待同步</span>
                  </div>
                )) : (
                  <div className="rounded-lg border border-dashed border-slate-200 p-4 text-center text-sm text-slate-500">暂无待同步事件</div>
                )}
              </div>
            </div>
          </div>
        </section>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">语义消息流</h2>
            <p className="text-sm text-slate-500">只展示高级语义载荷与压缩后的链路开销。</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[860px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">时间</th>
                  <th className="px-5 py-3">源</th>
                  <th className="px-5 py-3">目标</th>
                  <th className="px-5 py-3">意图</th>
                  <th className="px-5 py-3">载荷</th>
                  <th className="px-5 py-3">延迟</th>
                  <th className="px-5 py-3">结果</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {semanticNetwork.logs.slice().reverse().map((log) => (
                  <tr key={log.id} className="transition-colors hover:bg-orange-50/40">
                    <td className="px-5 py-4 text-slate-500">{log.time}</td>
                    <td className="px-5 py-4 font-medium text-slate-900">{log.source}</td>
                    <td className="px-5 py-4 text-slate-700">{log.target}</td>
                    <td className="px-5 py-4 text-slate-700">{log.intent}</td>
                    <td className="px-5 py-4 text-slate-700">{log.raw_bytes}B → {log.semantic_bytes}B</td>
                    <td className="px-5 py-4 text-slate-700">{log.latency_ms}ms</td>
                    <td className="px-5 py-4"><span className="rounded-full bg-orange-50 px-2.5 py-1 text-xs font-medium text-orange-600">{log.result}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">Mesh 事件回放</h2>
            <p className="text-sm text-slate-500">发现、广播、断网、同步动作审计。</p>
          </div>
          <div className="space-y-3 p-5">
            {meshEvents.length ? meshEvents.map((event) => (
              <div key={event.event_id} className="rounded-lg border border-slate-200 p-3 text-sm transition-all hover:border-orange-200 hover:bg-orange-50/30">
                <div className="flex items-center justify-between gap-3">
                  <span className="font-medium text-slate-900">{event.event_type}</span>
                  <span className="text-xs text-slate-500">#{event.event_seq}</span>
                </div>
                <div className="mt-1 text-xs text-slate-500">mode: {String(event.result.network_mode || networkMode)}</div>
              </div>
            )) : (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                点击上方动作生成 Mesh 事件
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

function SelectField({ label, value, onChange, children }: { label: string; value: string; onChange: (value: string) => void; children: ReactNode }) {
  return (
    <label className="block">
      <span className="mb-1 block text-xs font-medium text-slate-500">{label}</span>
      <select
        className="h-10 w-full rounded-lg border border-slate-200 bg-slate-50 px-3 text-sm text-slate-700 outline-none transition-all focus:border-orange-300 focus:bg-white focus:shadow-sm"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {children}
      </select>
    </label>
  );
}
