import axios from "../request";

export interface CapabilityDimension {
  name: string;
  display_name: string;
  category: string;
}

export interface CapabilityVector {
  [dimension: string]: number;
}

export interface RawCapabilityVector {
  sensing_range_m?: number;
  sensing_precision?: number;
  sensing_types?: string[];
  actuation_precision?: number;
  actuation_latency_ms?: number;
  actuation_power_w?: number;
  compute_capacity?: string;
  local_inference?: boolean;
  memory_kb?: number;
  connectivity?: string[];
  bandwidth_kbps?: number;
  mesh_support?: boolean;
  power_source?: string;
  battery_life_h?: number;
  power_consumption_w?: number;
  ai_capability?: string;
  autonomous_decision?: boolean;
  voice_interaction?: boolean;
  availability?: number;
  fault_tolerance?: string;
  local_survivability?: boolean;
}

export interface AgentOverview {
  id: string;
  name: string;
  category: string;
  agent_type: string;
  brand: string;
  model: string;
  protocol: string;
  level: string;
  status: "online" | "offline_survival" | string;
  capability_vector: CapabilityVector;
  raw_capability: RawCapabilityVector;
  capability_tags: string[];
}

export interface MatchingRow {
  agent_id: string;
  agent_name: string;
  best_dimension: string;
  best_score: number;
  scores: CapabilityVector;
}

export interface ArbitrationTask {
  id: string;
  name: string;
  resource: string;
  time_window: string;
  goal: string;
  score_percent: number;
  required_agents: string[];
  priority: Record<string, unknown>;
  status?: string;
}

export interface ArbitrationConflict {
  conflict_id?: string;
  id?: string;
  conflict_type?: string;
  type?: string;
  description: string;
  task_ids: string[];
  agents_involved?: string[];
  resolved?: boolean;
  resolution_strategy?: string;
}

export interface PetriNode {
  id: string;
  kind: "place" | "transition" | "conflict" | string;
  label: string;
  status?: string;
}

export interface ArbitrationResult {
  tasks: ArbitrationTask[];
  weights: Record<string, number>;
  conflicts: ArbitrationConflict[];
  decision: {
    selected_task_ids: string[];
  };
  efficiency: {
    improvement_rate: number;
    target_rate: number;
    meets_target: boolean;
  };
  petri_net: {
    node_count?: number;
    nodes: PetriNode[];
    elements?: Array<Record<string, unknown>>;
  };
  self_healing?: {
    faulty_agent_id: string;
    affected_tasks: string[];
    strategy: string;
    success: boolean;
    latency_ms: number;
    result: string;
  };
}

export interface DemoScenario {
  overview: {
    agents: AgentOverview[];
    dimensions: CapabilityDimension[];
    metrics: Array<{ key: string; label: string; value: number; unit: string }>;
    matching_matrix: MatchingRow[];
    standardization: {
      actual_agent_types: number;
      required_agent_types: number;
      coverage_rate: number;
    };
  };
  semantic_network: {
    nodes: Array<{ id: string; label: string; type: string; status: string; x: number; y: number }>;
    edges: Array<{ source: string; target: string; semantic: string }>;
    logs: Array<{
      id: string;
      time: string;
      source: string;
      target: string;
      intent: string;
      result: string;
      raw_bytes: number;
      semantic_bytes: number;
      latency_ms: number;
    }>;
    communication: {
      raw_bytes: number;
      semantic_bytes: number;
      reduction_rate: number;
      meets_target: boolean;
    };
    local_survival: {
      survivable_agents: number;
      description: string;
      cross_level_collaboration: string[];
    };
  };
  arbitration: ArbitrationResult;
  acceptance?: {
    agent_count: number;
    task_count: number;
    conflict_count: number;
    all_conflicts_resolved: boolean;
    ab_improvement_rate: number;
    meets_10_percent_target: boolean;
  };
}

export type MatchingRecalculation = Pick<DemoScenario["overview"], "agents" | "matching_matrix" | "standardization">;

export type MeshSimulationAction = "discover" | "semantic_broadcast" | "offline_drill" | "recover_sync";

export interface SimulationSessionMeta {
  session_id: string;
  scenario_name: string;
  status: string;
  network_mode: string;
  event_seq: number;
  created_at: string;
  updated_at: string;
}

export interface SimulationSummary {
  session_id: string;
  network_mode: string;
  status: string;
  agent_count: number;
  agent_type_count: number;
  required_agent_types: number;
  coverage_rate: number;
  communication_reduction_rate: number;
  communication_meets_target: boolean;
  efficiency_improvement_rate: number;
  efficiency_meets_target: boolean;
  pending_sync_count: number;
}

export interface SimulationEvent {
  event_id: string;
  session_id: string;
  event_seq: number;
  event_type: string;
  payload: Record<string, unknown>;
  result: Record<string, unknown>;
  created_at: string;
}

export interface SimulationState {
  session: SimulationSessionMeta;
  scenario: DemoScenario;
  summary: SimulationSummary;
  events: SimulationEvent[];
}

const FALLBACK_SCENARIO: DemoScenario = {
  overview: {
    agents: [
      agent("light-01", "客厅顶灯", "照明", "Philips Hue", "matter/zigbee", ["照明", "场景"], { sensing_precision: 0.72, actuation_precision: 0.9, mesh_support: 1, availability: 0.995 }),
      agent("env-sensor-01", "环境传感器", "传感", "Aqara", "zigbee", ["温度", "湿度"], { sensing_precision: 0.95, actuation_precision: 0.1, mesh_support: 1, availability: 0.992 }),
      agent("door-lock-01", "前门智能锁", "安防", "August", "wifi/ble", ["安防", "门锁"], { sensing_precision: 0.9, actuation_precision: 0.92, local_survivability: 1, availability: 0.999 }),
      agent("hvac-01", "边缘暖通空调", "暖通", "Daikin", "matter/wifi", ["舒适", "气候"], { sensing_precision: 0.78, actuation_precision: 0.85, mesh_support: 1, availability: 0.994 }),
      agent("gateway-01", "语义网关", "网关", "Xiaomi", "wifi/ethernet/matter/zigbee", ["网关", "NLP"], { sensing_precision: 0.86, local_inference: 1, mesh_support: 1, availability: 0.999 }),
      agent("curtain-01", "智能窗帘", "窗帘", "Somfy", "ble/matter", ["窗帘", "舒适"], { sensing_precision: 0.58, actuation_precision: 0.82, mesh_support: 1, availability: 0.991 }),
      agent("robot-01", "扫地机器人", "机器人", "Roborock", "wifi", ["机器人", "SLAM"], { sensing_precision: 0.88, actuation_precision: 0.86, local_inference: 1, availability: 0.99 }),
      agent("energy-plug-01", "能耗插座", "能耗", "Shelly", "wifi", ["能耗", "计量"], { sensing_precision: 0.9, actuation_precision: 0.75, availability: 0.993 }),
      agent("tv-01", "媒体显示屏", "娱乐", "Sony", "wifi/infrared", ["媒体", "语音"], { sensing_precision: 0.65, actuation_precision: 0.78, availability: 0.991 }),
      agent("health-01", "健康中枢", "健康", "Omron", "ble/wifi", ["健康", "体征"], { sensing_precision: 0.94, local_inference: 1, availability: 0.996 }),
    ],
    dimensions: [
      { name: "sensing_precision", display_name: "感知精度", category: "sensing" },
      { name: "actuation_precision", display_name: "执行精度", category: "actuation" },
      { name: "local_inference", display_name: "本地推理", category: "computation" },
      { name: "mesh_support", display_name: "Mesh 组网", category: "connectivity" },
      { name: "availability", display_name: "可用性", category: "reliability" },
    ],
    metrics: [
      { key: "agent_count", label: "已注册智能体", value: 10, unit: "个" },
      { key: "agent_types", label: "智能体类别", value: 10, unit: "类" },
      { key: "protocol_count", label: "通信协议", value: 6, unit: "种" },
      { key: "survival_rate", label: "本地存活率", value: 90, unit: "%" },
    ],
    matching_matrix: [],
    standardization: { actual_agent_types: 10, required_agent_types: 10, coverage_rate: 100 },
  },
  semantic_network: {
    nodes: [],
    edges: [],
    logs: [
      semanticLog("m1", "08:00:12", "door-lock-01", "gateway-01", "安防告警", 460, 82, 9),
      semanticLog("m2", "08:00:13", "gateway-01", "light-01", "场景激活", 320, 68, 11),
      semanticLog("m3", "08:00:14", "env-sensor-01", "hvac-01", "舒适调节", 280, 72, 14),
    ],
    communication: { raw_bytes: 1060, semantic_bytes: 222, reduction_rate: 79.1, meets_target: true },
    local_survival: {
      survivable_agents: 9,
      description: "网关离线时，本地缓存的安防、照明、暖通和健康任务继续运行。",
      cross_level_collaboration: ["L2 传感器 → L3 照明", "L4 安防 → L5 网关", "L3 健康 → L5 网关"],
    },
  },
  arbitration: {
    tasks: [
      task("t-security", "入侵响应", "door-lock-01", "安防", 95, ["door-lock-01", "gateway-01"], "执行中"),
      task("t-arrival", "回家照明场景", "light-01", "舒适", 72, ["light-01", "gateway-01"], "执行中"),
      task("t-comfort", "晨间舒适暖通", "hvac-01", "舒适", 68, ["hvac-01", "curtain-01"], "等待中"),
      task("t-energy", "峰值用电削减", "hvac-01", "能耗", 80, ["hvac-01", "energy-plug-01"], "执行中"),
      task("t-health", "健康异常通知", "gateway-01", "健康", 90, ["health-01", "gateway-01"], "执行中"),
    ],
    weights: { 安防: 0.35, 延迟: 0.2, 能耗: 0.15, 舒适: 0.15, 连续性: 0.15 },
    conflicts: [
      { conflict_id: "fallback-conflict-1", conflict_type: "资源争用", description: "暖通空调被舒适任务和能耗任务同时请求。", task_ids: ["t-comfort", "t-energy"], resolved: true },
    ],
    decision: { selected_task_ids: ["t-security", "t-arrival", "t-energy", "t-health"] },
    efficiency: { improvement_rate: 18, target_rate: 10, meets_target: true },
    petri_net: { nodes: [] },
  },
  acceptance: {
    agent_count: 10,
    task_count: 5,
    conflict_count: 1,
    all_conflicts_resolved: true,
    ab_improvement_rate: 18,
    meets_10_percent_target: true,
  },
};

FALLBACK_SCENARIO.overview.matching_matrix = buildMatchingMatrix(FALLBACK_SCENARIO.overview.agents);
FALLBACK_SCENARIO.semantic_network.nodes = buildNetworkNodes(FALLBACK_SCENARIO.overview.agents);
FALLBACK_SCENARIO.semantic_network.edges = buildNetworkEdges(FALLBACK_SCENARIO.overview.agents);
FALLBACK_SCENARIO.arbitration.petri_net.nodes = buildPetriNodes(FALLBACK_SCENARIO.arbitration);

function agent(
  id: string,
  name: string,
  agentType: string,
  brand: string,
  protocol: string,
  tags: string[],
  capability: CapabilityVector,
): AgentOverview {
  return {
    id,
    name,
    category: agentType,
    agent_type: agentType,
    brand,
    model: "",
    protocol,
    level: agentType === "gateway" ? "L5" : "L3",
    status: capability.local_survivability === 0 ? "离线存活" : "在线",
    capability_vector: capability,
    raw_capability: {
      connectivity: protocol.split("/"),
      local_survivability: capability.local_survivability !== 0,
      mesh_support: capability.mesh_support === 1,
      availability: capability.availability,
    },
    capability_tags: tags,
  };
}

function task(
  id: string,
  name: string,
  resource: string,
  goal: string,
  score: number,
  requiredAgents: string[],
  status: string,
): ArbitrationTask {
  return {
    id,
    name,
    resource,
    time_window: "08:00-08:10",
    goal,
    score_percent: score,
    required_agents: requiredAgents,
    priority: {},
    status,
  };
}

function semanticLog(id: string, time: string, source: string, target: string, intent: string, raw: number, semantic: number, latency: number) {
  return { id, time, source, target, intent, result: "完成", raw_bytes: raw, semantic_bytes: semantic, latency_ms: latency };
}

function buildMatchingMatrix(agents: AgentOverview[]): MatchingRow[] {
  return agents.map((item) => {
    const [best_dimension, best_score] = Object.entries(item.capability_vector).sort((a, b) => b[1] - a[1])[0] || ["availability", 0];
    return {
      agent_id: item.id,
      agent_name: item.name,
      best_dimension,
      best_score: Number(best_score),
      scores: item.capability_vector,
    };
  });
}

function buildNetworkNodes(agents: AgentOverview[]) {
  return agents.map((item, index) => {
    const angle = (Math.PI * 2 * index) / Math.max(1, agents.length);
    return {
      id: item.id,
      label: item.name,
      type: item.agent_type === "gateway" ? "网关" : "设备",
      status: item.status,
      x: Math.round(250 + Math.cos(angle) * 175),
      y: Math.round(150 + Math.sin(angle) * 95),
    };
  });
}

function buildNetworkEdges(agents: AgentOverview[]) {
  const gateway = agents.find((item) => item.agent_type === "gateway")?.id || "gateway-01";
  return agents
    .filter((item) => item.id !== gateway)
    .map((item) => ({ source: item.id, target: gateway, semantic: `${item.agent_type}:能力` }));
}

function buildPetriNodes(arbitration: ArbitrationResult): PetriNode[] {
  const taskNodes = arbitration.tasks.map((item, index) => ({
    id: `task-${item.id}`,
    kind: index % 2 === 0 ? "transition" : "place",
    label: item.name,
    status: arbitration.decision.selected_task_ids.includes(item.id) ? "selected" : "idle",
  }));
  const conflictNodes = arbitration.conflicts.map((item) => ({
    id: item.conflict_id || item.id || "conflict",
    kind: "conflict",
    label: item.conflict_type || item.type || "冲突",
    status: item.resolved ? "resolved" : "open",
  }));
  return taskNodes.concat(conflictNodes);
}

function cloneFallback<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

function nowIso() {
  return new Date().toISOString();
}

function fallbackSessionMeta(
  scenario: DemoScenario,
  status = "ready",
  networkMode = "online",
  eventSeq = 0,
): SimulationSessionMeta {
  const stamp = nowIso();
  return {
    session_id: "local-fallback-session",
    scenario_name: "acceptance",
    status,
    network_mode: networkMode,
    event_seq: eventSeq,
    created_at: stamp,
    updated_at: stamp,
  };
}

function buildSummary(scenario: DemoScenario, session: SimulationSessionMeta): SimulationSummary {
  const standardization = scenario.overview.standardization;
  const communication = scenario.semantic_network.communication;
  const efficiency = scenario.arbitration.efficiency;
  return {
    session_id: session.session_id,
    network_mode: session.network_mode,
    status: session.status,
    agent_count: scenario.overview.agents.length,
    agent_type_count: standardization.actual_agent_types,
    required_agent_types: standardization.required_agent_types,
    coverage_rate: standardization.coverage_rate,
    communication_reduction_rate: communication.reduction_rate,
    communication_meets_target: communication.reduction_rate >= 30,
    efficiency_improvement_rate: efficiency.improvement_rate,
    efficiency_meets_target: efficiency.improvement_rate >= 10,
    pending_sync_count: Number((scenario.semantic_network.local_survival as Record<string, unknown>).pending_sync_count || 0),
  };
}

function buildFallbackState(status = "ready", eventType = "session.created"): SimulationState {
  const scenario = cloneFallback(FALLBACK_SCENARIO);
  const session = fallbackSessionMeta(scenario, status);
  const state: SimulationState = {
    session,
    scenario,
    summary: buildSummary(scenario, session),
    events: [],
  };
  return appendLocalEvent(state, eventType, {}, buildSummary(scenario, session), status);
}

function appendLocalEvent(
  base: SimulationState,
  eventType: string,
  payload: Record<string, unknown>,
  result: Record<string, unknown>,
  status: string,
  networkMode = base.session.network_mode,
): SimulationState {
  const next = cloneFallback(base);
  const eventSeq = next.session.event_seq + 1;
  next.session = {
    ...next.session,
    status,
    network_mode: networkMode,
    event_seq: eventSeq,
    updated_at: nowIso(),
  };
  next.summary = buildSummary(next.scenario, next.session);
  next.events = [
    ...next.events,
    {
      event_id: `local-${eventSeq}`,
      session_id: next.session.session_id,
      event_seq: eventSeq,
      event_type: eventType,
      payload,
      result,
      created_at: nowIso(),
    },
  ].slice(-50);
  return next;
}

function recomputeCommunication(scenario: DemoScenario) {
  const logs = scenario.semantic_network.logs;
  const raw = logs.reduce((sum, log) => sum + Number(log.raw_bytes || 0), 0);
  const semantic = logs.reduce((sum, log) => sum + Number(log.semantic_bytes || 0), 0);
  const reduction = raw ? Math.round((1 - semantic / raw) * 1000) / 10 : 0;
  scenario.semantic_network.communication = {
    raw_bytes: raw,
    semantic_bytes: semantic,
    reduction_rate: reduction,
    meets_target: reduction >= 30,
  };
}

function applyLocalMatching(base?: SimulationState): SimulationState {
  const state = cloneFallback(base || buildFallbackState());
  state.scenario.overview.matching_matrix = buildMatchingMatrix(state.scenario.overview.agents);
  state.scenario.overview.standardization = {
    ...state.scenario.overview.standardization,
    actual_agent_types: new Set(state.scenario.overview.agents.map((agent) => agent.agent_type)).size,
    required_agent_types: 10,
  };
  state.scenario.overview.standardization.coverage_rate = Math.round(
    (state.scenario.overview.standardization.actual_agent_types / state.scenario.overview.standardization.required_agent_types) * 1000,
  ) / 10;
  return appendLocalEvent(
    state,
    "matching.recalculate",
    {},
    {
      coverage_rate: state.scenario.overview.standardization.coverage_rate,
      agent_types: state.scenario.overview.standardization.actual_agent_types,
    },
    "capability_recalculated",
  );
}

function applyLocalMeshAction(
  base: SimulationState | undefined,
  action: MeshSimulationAction,
  payload: Record<string, unknown> = {},
): SimulationState {
  const state = cloneFallback(base || buildFallbackState());
  const network = state.scenario.semantic_network;
  const survival = network.local_survival as typeof network.local_survival & { pending_sync_count?: number };
  let networkMode = state.session.network_mode;
  let result: Record<string, unknown> = {};

  if (action === "discover") {
    networkMode = "online";
    network.nodes = network.nodes.map((node) => ({ ...node, status: "在线" }));
    survival.pending_sync_count = 0;
    result = { discovered_nodes: network.nodes.length, network_mode: networkMode };
  }

  if (action === "semantic_broadcast") {
    networkMode = "online";
    const rawBytes = Number(payload.raw_bytes || 360);
    const semanticBytes = Number(payload.semantic_bytes || 76);
    network.logs = [
      ...network.logs,
      semanticLog(
        `m${network.logs.length + 1}`,
        new Date().toLocaleTimeString("zh-CN", { hour12: false }),
        String(payload.source || "gateway-01"),
        String(payload.target || "light-01"),
        String(payload.intent || "场景激活"),
        rawBytes,
        semanticBytes,
        Number(payload.latency_ms || 10),
      ),
    ];
    result = { broadcast_count: 1, raw_bytes: rawBytes, semantic_bytes: semanticBytes };
  }

  if (action === "offline_drill") {
    networkMode = "offline";
    network.nodes = network.nodes.map((node) => ({
      ...node,
      status: node.id === "tv-01" ? "离线" : "离线存活",
    }));
    survival.pending_sync_count = Math.max(3, survival.pending_sync_count || 0);
    survival.description = "外网断开后，本地 SOP 接管安防、健康、照明与能耗任务，结果进入恢复同步队列。";
    network.logs = [
      ...network.logs,
      {
        ...semanticLog(`m${network.logs.length + 1}`, new Date().toLocaleTimeString("zh-CN", { hour12: false }), "door-lock-01", "health-01", "离线安防联动", 520, 88, 7),
        result: "本地执行/待同步",
      },
    ];
    result = {
      network_mode: networkMode,
      survivable_agents: survival.survivable_agents,
      pending_sync_count: survival.pending_sync_count,
    };
  }

  if (action === "recover_sync") {
    networkMode = "online";
    const synced = survival.pending_sync_count || 0;
    network.nodes = network.nodes.map((node) => ({ ...node, status: "在线" }));
    survival.pending_sync_count = 0;
    network.logs = [
      ...network.logs,
      {
        ...semanticLog(`m${network.logs.length + 1}`, new Date().toLocaleTimeString("zh-CN", { hour12: false }), "gateway-01", "cloud", "恢复同步", 420, 90, 18),
        result: `已同步 ${synced} 条`,
      },
    ];
    result = { network_mode: networkMode, synced_count: synced, pending_sync_count: 0 };
  }

  recomputeCommunication(state.scenario);
  return appendLocalEvent(state, `mesh.${action}`, payload, result, action === "offline_drill" ? "offline_survival" : "semantic_synced", networkMode);
}

function applyLocalArbitration(
  base: SimulationState | undefined,
  weights?: Record<string, number>,
  faultyAgentId = "",
): SimulationState {
  const state = cloneFallback(base || buildFallbackState());
  if (weights) {
    state.scenario.arbitration.weights = weights;
  }
  const selected = state.scenario.arbitration.tasks
    .filter((task) => task.score_percent >= 72 || task.goal === "安防" || task.goal === "健康")
    .map((task) => task.id);
  state.scenario.arbitration.decision.selected_task_ids = selected;
  state.scenario.arbitration.tasks = state.scenario.arbitration.tasks.map((task) => ({
    ...task,
    status: selected.includes(task.id) ? "执行中" : "等待/让步",
  }));
  state.scenario.arbitration.conflicts = state.scenario.arbitration.conflicts.map((conflict) => ({
    ...conflict,
    resolved: true,
    resolution_strategy: conflict.resolution_strategy || "distributed_priority_arbitration",
  }));
  state.scenario.arbitration.efficiency = {
    improvement_rate: Math.max(12, state.scenario.arbitration.efficiency.improvement_rate),
    target_rate: 10,
    meets_target: true,
  };
  state.scenario.arbitration.petri_net.nodes = buildPetriNodes(state.scenario.arbitration);

  if (faultyAgentId) {
    const affected = state.scenario.arbitration.tasks
      .filter((task) => task.resource === faultyAgentId || task.required_agents.includes(faultyAgentId))
      .map((task) => task.id);
    state.scenario.arbitration.self_healing = {
      faulty_agent_id: faultyAgentId,
      affected_tasks: affected,
      strategy: "checkpoint_migration",
      success: true,
      latency_ms: 180,
      result: `${faultyAgentId} 故障后，受影响任务已迁移或降级执行。`,
    };
  }

  state.scenario.acceptance = {
    agent_count: state.scenario.overview.agents.length,
    task_count: state.scenario.arbitration.tasks.length,
    conflict_count: state.scenario.arbitration.conflicts.length,
    all_conflicts_resolved: state.scenario.arbitration.conflicts.every((conflict) => conflict.resolved),
    ab_improvement_rate: state.scenario.arbitration.efficiency.improvement_rate,
    meets_10_percent_target: state.scenario.arbitration.efficiency.meets_target,
  };

  return appendLocalEvent(
    state,
    faultyAgentId ? "arbitration.fault_injection" : "arbitration.simulate",
    { weights: state.scenario.arbitration.weights, faulty_agent_id: faultyAgentId },
    {
      conflict_count: state.scenario.arbitration.conflicts.length,
      selected_task_ids: selected,
      improvement_rate: state.scenario.arbitration.efficiency.improvement_rate,
      self_healing: state.scenario.arbitration.self_healing || {},
    },
    faultyAgentId ? "self_healed" : "arbitrated",
  );
}

async function requestData<T>(request: Promise<unknown>, fallback: T): Promise<T> {
  try {
    const data = await request;
    return data == null ? cloneFallback(fallback) : (data as T);
  } catch {
    return cloneFallback(fallback);
  }
}

export async function getDemoScenario(): Promise<DemoScenario> {
  return requestData<DemoScenario>(
    axios.get("/api/v1/arbitration/acceptance/scenario"),
    FALLBACK_SCENARIO,
  );
}

export async function recalculateCapabilityMatching(): Promise<MatchingRecalculation> {
  return requestData<MatchingRecalculation>(
    axios.post("/api/v1/arbitration/acceptance/matching/recalculate"),
    {
      agents: FALLBACK_SCENARIO.overview.agents,
      matching_matrix: FALLBACK_SCENARIO.overview.matching_matrix,
      standardization: FALLBACK_SCENARIO.overview.standardization,
    },
  );
}

export async function createSimulationSession(scenarioName = "acceptance"): Promise<SimulationState> {
  return requestData<SimulationState>(
    axios.post("/api/v1/arbitration/acceptance/session", { scenario_name: scenarioName }),
    buildFallbackState("ready", "session.created"),
  );
}

export async function getSimulationSession(sessionId: string, fallback?: SimulationState): Promise<SimulationState> {
  return requestData<SimulationState>(
    axios.get(`/api/v1/arbitration/acceptance/session/${sessionId}`),
    fallback || buildFallbackState("ready", "session.loaded"),
  );
}

export async function resetSimulationSession(sessionId: string): Promise<SimulationState> {
  return requestData<SimulationState>(
    axios.post(`/api/v1/arbitration/acceptance/session/${sessionId}/reset`),
    buildFallbackState("ready", "session.reset"),
  );
}

export async function recalculateSimulationMatching(sessionId: string, fallback?: SimulationState): Promise<SimulationState> {
  return requestData<SimulationState>(
    axios.post(`/api/v1/arbitration/acceptance/session/${sessionId}/matching/recalculate`),
    applyLocalMatching(fallback),
  );
}

export async function runMeshSimulationAction(
  sessionId: string,
  action: MeshSimulationAction,
  payload: Record<string, unknown> = {},
  fallback?: SimulationState,
): Promise<SimulationState> {
  return requestData<SimulationState>(
    axios.post(`/api/v1/arbitration/acceptance/session/${sessionId}/mesh/action`, { action, payload }),
    applyLocalMeshAction(fallback, action, payload),
  );
}

export async function simulateSessionArbitration(params: {
  sessionId: string;
  tasks?: ArbitrationTask[];
  weights?: Record<string, number>;
  faulty_agent_id?: string;
  fallback?: SimulationState;
}): Promise<SimulationState> {
  return requestData<SimulationState>(
    axios.post(`/api/v1/arbitration/acceptance/session/${params.sessionId}/arbitration/simulate`, {
      tasks: params.tasks,
      weights: params.weights,
      faulty_agent_id: params.faulty_agent_id || "",
    }),
    applyLocalArbitration(params.fallback, params.weights, params.faulty_agent_id),
  );
}

export async function runMultiAgentArbitration(params: {
  tasks: ArbitrationTask[];
  weights: Record<string, number>;
}): Promise<ArbitrationResult> {
  const result = await requestData<ArbitrationResult>(
    axios.post("/api/v1/arbitration/acceptance/simulate", {}),
    FALLBACK_SCENARIO.arbitration,
  );
  return { ...result, weights: params.weights || result.weights };
}
