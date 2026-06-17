import {
  MeshSimulationAction,
  SimulationState,
  createSimulationSession,
  getSimulationSession,
  recalculateSimulationMatching,
  resetSimulationSession,
  runMeshSimulationAction,
  simulateSessionArbitration,
} from "@/controllers/API/multiAgent";
import { toast } from "@/components/bs-ui/toast/use-toast";
import { createContext, ReactNode, useCallback, useContext, useEffect, useMemo, useState } from "react";

type SessionAction =
  | "session.create"
  | "session.refresh"
  | "session.reset"
  | "matching.recalculate"
  | `mesh.${MeshSimulationAction}`
  | "arbitration.simulate"
  | "arbitration.fault_injection";

interface MultiAgentSessionContextValue {
  state: SimulationState | null;
  loading: boolean;
  activeAction: SessionAction | null;
  error: string | null;
  refreshSession: () => Promise<void>;
  resetSession: () => Promise<void>;
  recalculateMatching: () => Promise<void>;
  runMeshAction: (action: MeshSimulationAction, payload?: Record<string, unknown>) => Promise<void>;
  runArbitration: (weights?: Record<string, number>) => Promise<void>;
  injectFault: (faultyAgentId: string, weights?: Record<string, number>) => Promise<void>;
}

const MultiAgentSessionContext = createContext<MultiAgentSessionContextValue | null>(null);

export function MultiAgentSessionProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<SimulationState | null>(null);
  const [loading, setLoading] = useState(true);
  const [activeAction, setActiveAction] = useState<SessionAction | null>("session.create");
  const [error, setError] = useState<string | null>(null);

  const runAction = useCallback(
    async (
      action: SessionAction,
      runner: (current: SimulationState | null) => Promise<SimulationState>,
      successMessage: string,
    ) => {
      setActiveAction(action);
      setError(null);
      try {
        const next = await runner(state);
        setState(next);
        toast({ variant: "success", description: successMessage });
      } catch (err) {
        const message = typeof err === "string" ? err : "仿真动作执行失败";
        setError(message);
        toast({ variant: "error", description: message });
      } finally {
        setActiveAction(null);
        setLoading(false);
      }
    },
    [state],
  );

  useEffect(() => {
    let alive = true;
    setLoading(true);
    setActiveAction("session.create");
    createSimulationSession()
      .then((next) => {
        if (alive) setState(next);
      })
      .catch((err) => {
        if (!alive) return;
        const message = typeof err === "string" ? err : "仿真会话初始化失败";
        setError(message);
      })
      .finally(() => {
        if (!alive) return;
        setLoading(false);
        setActiveAction(null);
      });
    return () => {
      alive = false;
    };
  }, []);

  const refreshSession = useCallback(async () => {
    if (!state) return;
    await runAction(
      "session.refresh",
      (current) => getSimulationSession(current?.session.session_id || state.session.session_id, current || state),
      "仿真状态已刷新",
    );
  }, [runAction, state]);

  const resetSession = useCallback(async () => {
    if (!state) return;
    await runAction("session.reset", () => resetSimulationSession(state.session.session_id), "仿真场景已重置");
  }, [runAction, state]);

  const recalculateMatching = useCallback(async () => {
    if (!state) return;
    await runAction(
      "matching.recalculate",
      (current) => recalculateSimulationMatching(state.session.session_id, current || state),
      "能力匹配已重新计算",
    );
  }, [runAction, state]);

  const runMeshAction = useCallback(
    async (action: MeshSimulationAction, payload: Record<string, unknown> = {}) => {
      if (!state) return;
      await runAction(
        `mesh.${action}`,
        (current) => runMeshSimulationAction(state.session.session_id, action, payload, current || state),
        {
          discover: "节点发现完成",
          semantic_broadcast: "语义广播已写入消息流",
          offline_drill: "断网演练已进入本地存活模式",
          recover_sync: "恢复同步已完成",
        }[action],
      );
    },
    [runAction, state],
  );

  const runArbitration = useCallback(
    async (weights?: Record<string, number>) => {
      if (!state) return;
      await runAction(
        "arbitration.simulate",
        (current) =>
          simulateSessionArbitration({
            sessionId: state.session.session_id,
            weights: weights || state.scenario.arbitration.weights,
            fallback: current || state,
          }),
        "仲裁仿真已完成",
      );
    },
    [runAction, state],
  );

  const injectFault = useCallback(
    async (faultyAgentId: string, weights?: Record<string, number>) => {
      if (!state || !faultyAgentId) return;
      await runAction(
        "arbitration.fault_injection",
        (current) =>
          simulateSessionArbitration({
            sessionId: state.session.session_id,
            weights: weights || state.scenario.arbitration.weights,
            faulty_agent_id: faultyAgentId,
            fallback: current || state,
          }),
        "故障注入与自愈流程已完成",
      );
    },
    [runAction, state],
  );

  const value = useMemo<MultiAgentSessionContextValue>(
    () => ({
      state,
      loading,
      activeAction,
      error,
      refreshSession,
      resetSession,
      recalculateMatching,
      runMeshAction,
      runArbitration,
      injectFault,
    }),
    [
      state,
      loading,
      activeAction,
      error,
      refreshSession,
      resetSession,
      recalculateMatching,
      runMeshAction,
      runArbitration,
      injectFault,
    ],
  );

  return <MultiAgentSessionContext.Provider value={value}>{children}</MultiAgentSessionContext.Provider>;
}

export function useMultiAgentSession() {
  const context = useContext(MultiAgentSessionContext);
  if (!context) {
    throw new Error("useMultiAgentSession must be used inside MultiAgentSessionProvider");
  }
  return context;
}
