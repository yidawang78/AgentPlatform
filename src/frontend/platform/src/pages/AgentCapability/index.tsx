import { AgentOverview } from "@/controllers/API/multiAgent";
import { useMultiAgentSession } from "@/pages/MultiAgentPage/session";
import { Boxes, Cpu, Database, Filter, GitCompare, RefreshCcw, Search, ShieldCheck } from "lucide-react";
import { Fragment, useMemo, useState } from "react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";

export default function AgentCapability() {
  const { t } = useTranslation();
  const { state, loading, activeAction, recalculateMatching } = useMultiAgentSession();
  const [keyword, setKeyword] = useState("");
  const [typeFilter, setTypeFilter] = useState("all");
  const [protocolFilter, setProtocolFilter] = useState("all");
  const [selectedAgentId, setSelectedAgentId] = useState<string | null>(null);

  const scenario = state?.scenario;

  const typeOptions = useMemo(() => {
    const agents = scenario?.overview.agents || [];
    return Array.from(new Set(agents.map((agent) => agent.category || agent.agent_type))).filter(Boolean);
  }, [scenario]);

  const protocolOptions = useMemo(() => {
    const agents = scenario?.overview.agents || [];
    return Array.from(
      new Set(agents.flatMap((agent) => agent.protocol.split("/").map((item) => item.trim()).filter(Boolean))),
    );
  }, [scenario]);

  const agents = useMemo(() => {
    const list = scenario?.overview.agents || [];
    const normalized = keyword.trim().toLowerCase();
    return list.filter((agent) => {
      const matchesKeyword =
        !normalized ||
        [agent.name, agent.category, agent.brand, agent.model, agent.protocol]
          .join(" ")
          .toLowerCase()
          .includes(normalized);
      const matchesType = typeFilter === "all" || agent.category === typeFilter || agent.agent_type === typeFilter;
      const matchesProtocol = protocolFilter === "all" || agent.protocol.split("/").includes(protocolFilter);
      return matchesKeyword && matchesType && matchesProtocol;
    });
  }, [keyword, protocolFilter, scenario, typeFilter]);

  const dimensionLabels = useMemo(() => {
    const dimensions = scenario?.overview.dimensions || [];
    if (!dimensions.length) {
      return [
        ["sense", "感知"],
        ["compute", "计算"],
        ["execute", "执行"],
        ["communication", "通信"],
        ["energy", "能量"],
        ["security", "安全"],
        ["reliability", "可靠"],
        ["local_survival", "本地存活"],
      ] as const;
    }
    return dimensions.map((dimension) => [
      dimension.name,
      dimension.display_name || dimension.name,
    ] as const);
  }, [scenario]);

  const selectedAgent = useMemo(() => {
    if (!scenario) return null;
    return agents.find((agent) => agent.id === selectedAgentId) || agents[0] || scenario.overview.agents[0] || null;
  }, [agents, scenario, selectedAgentId]);

  const matchingEvents = useMemo(
    () => (state?.events || []).filter((event) => event.event_type.startsWith("matching.")).slice(-5).reverse(),
    [state],
  );

  if (loading || !scenario) {
    return <div className="flex h-full items-center justify-center text-sm text-slate-500">{t("agentCapability.loading") ?? "加载能力画像..."}</div>;
  }

  const standardization = scenario.overview.standardization;
  const recalculating = activeAction === "matching.recalculate";

  return (
    <div className="h-full overflow-y-auto p-4 sm:p-6">
      <div className="mb-5 grid gap-4 md:grid-cols-2 xl:grid-cols-4">
        {scenario.overview.metrics.map((metric, index) => {
          const Icon = [Boxes, Database, Cpu, GitCompare][index] || Boxes;
          return (
            <MetricCard
              key={metric.key}
              icon={<Icon className="h-5 w-5" />}
              label={metric.label}
              value={`${metric.value}${metric.unit}`}
              hint={index === 1 ? "不少于 10 类跨品牌智能体" : "能力模型标准化指标"}
            />
          );
        })}
      </div>

      <div className="mb-5 grid gap-5 xl:grid-cols-[1.2fr_0.8fr]">
        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:shadow-md sm:p-5">
          <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-950">能力向量化仿真控制</h2>
              <p className="mt-1 text-sm text-slate-500">搜索、类型和协议筛选即时作用于当前标准化空间。</p>
            </div>
            <button
              className="inline-flex h-10 items-center justify-center gap-2 rounded-lg bg-primary px-4 text-sm font-medium text-primary-foreground transition-all duration-200 hover:-translate-y-0.5 hover:bg-orange-600 hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-60"
              disabled={recalculating}
              onClick={recalculateMatching}
            >
              <RefreshCcw className={`h-4 w-4 ${recalculating ? "animate-spin" : ""}`} />
              {recalculating ? "重算中" : "重新计算匹配"}
            </button>
          </div>

          <div className="mt-4 grid gap-3 lg:grid-cols-[1.2fr_0.8fr_0.8fr]">
            <label className="flex h-10 items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 text-sm text-slate-500 transition-all focus-within:border-orange-300 focus-within:bg-white focus-within:shadow-sm">
              <Search className="h-4 w-4" />
              <input
                className="min-w-0 flex-1 bg-transparent outline-none"
                placeholder="搜索智能体、品牌或协议"
                value={keyword}
                onChange={(event) => setKeyword(event.target.value)}
              />
            </label>
            <SelectFilter icon={<Filter className="h-4 w-4" />} value={typeFilter} onChange={setTypeFilter}>
              <option value="all">全部类型</option>
              {typeOptions.map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </SelectFilter>
            <SelectFilter icon={<GitCompare className="h-4 w-4" />} value={protocolFilter} onChange={setProtocolFilter}>
              <option value="all">全部协议</option>
              {protocolOptions.map((item) => (
                <option key={item} value={item}>{item}</option>
              ))}
            </SelectFilter>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:shadow-md sm:p-5">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-base font-semibold text-slate-950">标准化覆盖率</h2>
              <p className="mt-1 text-sm text-slate-500">{standardization.actual_agent_types}/{standardization.required_agent_types} 类跨品牌智能体</p>
            </div>
            <div
              className="grid h-20 w-20 place-items-center rounded-full text-sm font-semibold text-slate-950"
              style={{
                background: `conic-gradient(hsl(var(--primary)) ${standardization.coverage_rate}%, #e2e8f0 0)`,
              }}
            >
              <div className="grid h-14 w-14 place-items-center rounded-full bg-white">{standardization.coverage_rate}%</div>
            </div>
          </div>
          <div className="mt-4 grid grid-cols-3 gap-2 text-center text-xs">
            <StatusPill label="筛选结果" value={`${agents.length} 个`} />
            <StatusPill label="维度数" value={`${dimensionLabels.length} 个`} />
            <StatusPill label="事件序号" value={`#${state?.session.event_seq || 0}`} />
          </div>
        </section>
      </div>

      <div className="grid gap-5 xl:grid-cols-[1.25fr_0.75fr]">
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-slate-100 px-5 py-4">
            <div>
              <h2 className="text-base font-semibold text-slate-950">能力向量列表</h2>
              <p className="text-sm text-slate-500">点击行可查看该智能体归一化能力条。</p>
            </div>
            <span className="rounded-full bg-orange-50 px-3 py-1 text-xs font-medium text-orange-700">
              {agents.length} / {scenario.overview.agents.length} 个
            </span>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full min-w-[820px] text-left text-sm">
              <thead className="bg-slate-50 text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-5 py-3">智能体</th>
                  <th className="px-5 py-3">类型</th>
                  <th className="px-5 py-3">协议</th>
                  <th className="px-5 py-3">状态</th>
                  <th className="px-5 py-3">最佳维度</th>
                  <th className="px-5 py-3">能力标签</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {agents.map((agent) => {
                  const matching = scenario.overview.matching_matrix.find((row) => row.agent_id === agent.id);
                  const active = selectedAgent?.id === agent.id;
                  return (
                    <tr
                      key={agent.id}
                      className={`cursor-pointer transition-all duration-150 hover:bg-orange-50/50 ${active ? "bg-orange-50/70" : ""}`}
                      onClick={() => setSelectedAgentId(agent.id)}
                    >
                      <td className="px-5 py-4">
                        <div className="font-medium text-slate-950">{agent.name}</div>
                        <div className="text-xs text-slate-500">{agent.brand} · {agent.model || "标准模板"}</div>
                      </td>
                      <td className="px-5 py-4 text-slate-700">{agent.category}</td>
                      <td className="px-5 py-4 text-slate-700">{agent.protocol}</td>
                      <td className="px-5 py-4">
                        <span className="rounded-full bg-orange-50 px-2.5 py-1 text-xs font-medium text-orange-600">{agent.status}</span>
                      </td>
                      <td className="px-5 py-4 text-slate-700">
                        {matching?.best_dimension || "-"} · {Math.round((matching?.best_score || 0) * 100)}
                      </td>
                      <td className="px-5 py-4">
                        <div className="flex flex-wrap gap-1.5">
                          {agent.capability_tags.map((tag) => (
                            <span key={tag} className="rounded border border-slate-200 px-2 py-1 text-xs text-slate-600 transition-colors hover:border-orange-200 hover:text-primary">{tag}</span>
                          ))}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">智能体能力详情</h2>
            <p className="text-sm text-slate-500">归一化值越高代表该维度适配度越强。</p>
          </div>
          <div className="space-y-4 p-5">
            {selectedAgent ? (
              <AgentDetail agent={selectedAgent} dimensionLabels={dimensionLabels} />
            ) : (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">无匹配智能体</div>
            )}
          </div>
        </section>
      </div>

      <div className="mt-5 grid gap-5 xl:grid-cols-[1.35fr_0.65fr]">
        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">匹配矩阵热力图</h2>
            <p className="text-sm text-slate-500">悬停格子可查看具体分值，当前筛选不改变全局矩阵。</p>
          </div>
          <div className="overflow-x-auto p-5">
            <div
              className="grid min-w-[760px] gap-1 text-xs"
              style={{ gridTemplateColumns: `112px repeat(${dimensionLabels.length}, minmax(58px, 1fr))` }}
            >
              <div />
              {dimensionLabels.map(([key, label]) => <div key={key} className="py-2 text-center text-slate-500">{label}</div>)}
              {scenario.overview.agents.map((agent) => (
                <Fragment key={agent.id}>
                  <div className="flex items-center truncate pr-2 font-medium text-slate-700">{agent.name}</div>
                  {dimensionLabels.map(([key]) => {
                    const value = agent.capability_vector[key] || 0;
                    return (
                      <div
                        key={`${agent.id}-${key}`}
                        title={`${agent.name} · ${key}: ${Math.round(value * 100)}`}
                        className="flex h-10 items-center justify-center rounded text-[11px] font-medium text-slate-900 transition-all duration-150 hover:z-10 hover:scale-110 hover:ring-2 hover:ring-orange-300"
                        style={{ backgroundColor: `hsl(var(--primary) / ${0.12 + value * 0.68})` }}
                      >
                        {Math.round(value * 100)}
                      </div>
                    );
                  })}
                </Fragment>
              ))}
            </div>
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white shadow-sm">
          <div className="border-b border-slate-100 px-5 py-4">
            <h2 className="text-base font-semibold text-slate-950">匹配事件回放</h2>
            <p className="text-sm text-slate-500">仅展示能力匹配相关事件。</p>
          </div>
          <div className="space-y-3 p-5">
            {matchingEvents.length ? matchingEvents.map((event) => (
              <div key={event.event_id} className="rounded-lg border border-slate-200 p-3 text-sm transition-all hover:border-orange-200 hover:bg-orange-50/30">
                <div className="flex items-center justify-between gap-3">
                  <span className="font-medium text-slate-900">{event.event_type}</span>
                  <span className="text-xs text-slate-500">#{event.event_seq}</span>
                </div>
                <div className="mt-1 text-xs text-slate-500">覆盖率 {String(event.result.coverage_rate || standardization.coverage_rate)}%</div>
              </div>
            )) : (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center text-sm text-slate-500">
                点击“重新计算匹配”生成能力事件
              </div>
            )}
          </div>
        </section>
      </div>
    </div>
  );
}

function MetricCard({ icon, label, value, hint }: { icon: ReactNode; label: string; value: string; hint: string }) {
  return (
    <div className="group rounded-xl border border-slate-200 bg-white p-4 shadow-sm transition-all duration-200 hover:-translate-y-1 hover:border-orange-200 hover:shadow-md">
      <div className="mb-3 flex h-9 w-9 items-center justify-center rounded-lg bg-orange-50 text-primary transition-transform duration-200 group-hover:scale-110">{icon}</div>
      <div className="text-sm text-slate-500">{label}</div>
      <div className="mt-1 text-2xl font-semibold text-slate-950">{value}</div>
      <div className="mt-2 text-xs text-slate-400">{hint}</div>
    </div>
  );
}

function SelectFilter({ icon, value, onChange, children }: { icon: ReactNode; value: string; onChange: (value: string) => void; children: ReactNode }) {
  return (
    <label className="flex h-10 items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 text-sm text-slate-500 transition-all focus-within:border-orange-300 focus-within:bg-white focus-within:shadow-sm">
      {icon}
      <select
        className="min-w-0 flex-1 bg-transparent text-slate-700 outline-none"
        value={value}
        onChange={(event) => onChange(event.target.value)}
      >
        {children}
      </select>
    </label>
  );
}

function StatusPill({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-slate-50 p-2 transition-colors hover:bg-orange-50">
      <div className="text-slate-500">{label}</div>
      <div className="mt-1 font-semibold text-slate-950">{value}</div>
    </div>
  );
}

function AgentDetail({ agent, dimensionLabels }: { agent: AgentOverview; dimensionLabels: readonly (readonly [string, string])[] }) {
  return (
    <>
      <div className="rounded-xl bg-slate-50 p-4">
        <div className="flex items-start justify-between gap-4">
          <div>
            <div className="text-lg font-semibold text-slate-950">{agent.name}</div>
            <div className="mt-1 text-sm text-slate-500">{agent.brand} · {agent.protocol}</div>
          </div>
          <ShieldCheck className="h-5 w-5 text-primary" />
        </div>
        <div className="mt-3 flex flex-wrap gap-2">
          {agent.capability_tags.map((tag) => (
            <span key={tag} className="rounded-full bg-white px-2.5 py-1 text-xs text-slate-600 shadow-sm">{tag}</span>
          ))}
        </div>
      </div>
      <div className="space-y-3">
        {dimensionLabels.map(([key, label]) => {
          const value = agent.capability_vector[key] || 0;
          return (
            <div key={key}>
              <div className="mb-1 flex justify-between text-sm">
                <span className="font-medium text-slate-700">{label}</span>
                <span className="text-slate-500">{Math.round(value * 100)}%</span>
              </div>
              <div className="h-2 rounded-full bg-slate-100">
                <div className="h-2 rounded-full bg-primary transition-all duration-500" style={{ width: `${Math.round(value * 100)}%` }} />
              </div>
            </div>
          );
        })}
      </div>
    </>
  );
}
