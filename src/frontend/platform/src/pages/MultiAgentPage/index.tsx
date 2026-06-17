import { useEffect, useMemo, useRef, useState } from "react";
import type { ReactNode } from "react";
import { useTranslation } from "react-i18next";
import { NavLink, Outlet, useLocation } from "react-router-dom";
import { CheckCircle2, Network, RefreshCcw, RotateCcw, ShieldCheck } from "lucide-react";
import { MultiAgentSessionProvider, useMultiAgentSession } from "./session";

export default function MultiAgentPage() {
  return (
    <MultiAgentSessionProvider>
      <MultiAgentShell />
    </MultiAgentSessionProvider>
  );
}

function MultiAgentShell() {
  const { t } = useTranslation();
  const location = useLocation();
  const { state, loading, activeAction, refreshSession, resetSession } = useMultiAgentSession();

  const tabs = useMemo(
    () => [
      { key: "overview", label: t("multiAgent.tabs.overview"), path: "/multi-agent/overview" },
      { key: "capability", label: t("multiAgent.tabs.capability"), path: "/multi-agent/capability" },
      { key: "mesh", label: t("multiAgent.tabs.mesh"), path: "/multi-agent/mesh" },
      { key: "arbitration", label: t("multiAgent.tabs.arbitration"), path: "/multi-agent/arbitration" },
    ],
    [t],
  );

  const tabRefs = useRef<(HTMLAnchorElement | null)[]>([]);
  const [indicatorStyle, setIndicatorStyle] = useState({ left: 0, width: 0 });

  const activeIndex = Math.max(0, tabs.findIndex((tab) => location.pathname.includes(tab.key)));

  useEffect(() => {
    const updateIndicator = () => {
      const el = tabRefs.current[activeIndex];
      if (!el?.parentElement) return;
      setIndicatorStyle({
        left: el.offsetLeft,
        width: el.offsetWidth,
      });
    };
    updateIndicator();
    window.addEventListener("resize", updateIndicator);
    return () => window.removeEventListener("resize", updateIndicator);
  }, [activeIndex, location.pathname]);

  const summary = state?.summary;
  const buttonDisabled = loading || !!activeAction;
  const sessionDisplay = summary?.session_id === "local-fallback-session"
    ? t("multiAgent.session.localFallback")
    : summary?.session_id || (loading ? t("multiAgent.session.initializing") : t("multiAgent.session.localSimulation"));

  return (
    <div className="multi-agent-night-surface flex h-full flex-col bg-slate-50">
      <div className="shrink-0 border-b border-slate-200 bg-white/95 px-4 py-3 shadow-sm backdrop-blur sm:px-6">
        <div className="flex flex-col gap-4 xl:flex-row xl:items-center xl:justify-between">
          <div>
            <h1 className="text-xl font-semibold text-slate-950 sm:text-2xl">{t("multiAgent.title") ?? "多智能体协同"}</h1>
            <p className="mt-0.5 text-xs text-slate-500 sm:text-sm">{t("multiAgent.subtitle")}</p>
          </div>
          <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
            <div className="relative grid shrink-0 grid-cols-4 rounded-xl bg-slate-100 p-1 shadow-inner sm:flex">
              <div
                className="absolute top-1 h-[calc(100%-8px)] rounded-lg bg-primary shadow-sm transition-all duration-300 ease-out"
                style={{
                  left: indicatorStyle.left,
                  width: indicatorStyle.width,
                  opacity: indicatorStyle.width > 0 ? 1 : 0,
                }}
              />
              {tabs.map((tab, i) => (
                <NavLink
                  key={tab.key}
                  to={tab.path}
                  ref={(el) => {
                    tabRefs.current[i] = el;
                  }}
                  className={`relative z-10 rounded-lg px-3 py-2 text-center text-xs font-medium transition-all duration-200 sm:px-5 sm:text-sm ${
                    i === activeIndex
                      ? "text-primary-foreground"
                      : "text-slate-600 hover:-translate-y-0.5 hover:text-slate-900"
                  }`}
                >
                  {tab.label}
                </NavLink>
              ))}
            </div>
            <div className="flex gap-2">
              <button
                className="inline-flex h-9 items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 transition-all hover:-translate-y-0.5 hover:border-orange-200 hover:text-primary hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-50"
                disabled={buttonDisabled}
                onClick={refreshSession}
              >
                <RefreshCcw className={`h-4 w-4 ${activeAction === "session.refresh" ? "animate-spin" : ""}`} />
                {t("multiAgent.actions.refresh")}
              </button>
              <button
                className="inline-flex h-9 items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 text-sm font-medium text-slate-700 transition-all hover:-translate-y-0.5 hover:border-orange-200 hover:text-primary hover:shadow-sm disabled:cursor-not-allowed disabled:opacity-50"
                disabled={buttonDisabled}
                onClick={resetSession}
              >
                <RotateCcw className={`h-4 w-4 ${activeAction === "session.reset" ? "animate-spin" : ""}`} />
                {t("multiAgent.actions.reset")}
              </button>
            </div>
          </div>
        </div>
        <div className="mt-4 grid gap-3 lg:grid-cols-4">
          <StatusChip
            icon={<CheckCircle2 className="h-4 w-4" />}
            label={t("multiAgent.metrics.session")}
            value={sessionDisplay}
            status={summary?.status || "ready"}
          />
          <StatusChip
            icon={<ShieldCheck className="h-4 w-4" />}
            label={t("multiAgent.metrics.coverage")}
            value={`${summary?.agent_type_count || 0}/${summary?.required_agent_types || 10} 类`}
            status={`${summary?.coverage_rate || 0}%`}
          />
          <StatusChip
            icon={<Network className="h-4 w-4" />}
            label={t("multiAgent.metrics.communicationReduction")}
            value={`${summary?.communication_reduction_rate || 0}%`}
            status={summary?.communication_meets_target ? t("multiAgent.metrics.target30") : t("multiAgent.metrics.notMet")}
          />
          <StatusChip
            icon={<CheckCircle2 className="h-4 w-4" />}
            label={t("multiAgent.metrics.arbitrationEfficiency")}
            value={`${summary?.efficiency_improvement_rate || 0}%`}
            status={summary?.efficiency_meets_target ? t("multiAgent.metrics.target10") : t("multiAgent.metrics.notMet")}
          />
        </div>
      </div>
      <div className="min-h-0 flex-1">
        <Outlet />
      </div>
    </div>
  );
}

function StatusChip({ icon, label, value, status }: { icon: ReactNode; label: string; value: string; status: string }) {
  return (
    <div className="group min-w-0 rounded-xl border border-slate-200 bg-slate-50 px-3 py-2 transition-all duration-200 hover:-translate-y-0.5 hover:border-orange-200 hover:bg-white hover:shadow-sm">
      <div className="flex items-center gap-2 text-xs text-slate-500">
        <span className="text-primary transition-transform duration-200 group-hover:scale-110">{icon}</span>
        <span>{label}</span>
      </div>
      <div className="mt-1 flex items-end justify-between gap-2">
        <span className="truncate text-sm font-semibold text-slate-950">{value}</span>
        <span className="shrink-0 text-[11px] text-slate-500">{status}</span>
      </div>
    </div>
  );
}
