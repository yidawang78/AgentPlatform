"""去中心化发现与组网

基于 mDNS/DNS-SD 的局域网智能体发现、能力广播、自动组网、网关选举、拓扑感知。
由于跨平台兼容性考虑，mDNS 部分提供模拟实现和真实 avahi/zeroconf 接口。
"""

import time
from dataclasses import dataclass, field

from pydantic import BaseModel, Field


# ── 拓扑数据模型 ──────────────────────────────────────────────


class NeighborInfo(BaseModel):
    """邻居节点信息"""
    agent_id: str
    agent_type: str = ""
    address: str = ""          # IP:port
    capabilities_summary: dict = Field(default_factory=dict)  # 能力摘要（压缩版能力向量）
    signal_strength: float = 1.0   # 信号强度 0-1
    hop_count: int = 1
    last_seen_ms: float = Field(default_factory=lambda: time.time() * 1000)
    is_gateway: bool = False
    mesh_role: str = "peer"     # peer | gateway | bridge


class MeshTopology(BaseModel):
    """Mesh 拓扑快照"""
    node_id: str
    neighbors: dict[str, NeighborInfo] = Field(default_factory=dict)  # agent_id → info
    gateway_id: str = ""
    mesh_size: int = 0
    connected: bool = False
    last_update_ms: float = Field(default_factory=lambda: time.time() * 1000)


class CapabilityAdvertisement(BaseModel):
    """能力广播消息"""
    agent_id: str
    agent_type: str
    capabilities: dict = Field(default_factory=dict)   # 压缩后的关键能力
    mesh_support: bool = False
    can_be_gateway: bool = False
    ttl: int = 5           # 广播跳数
    timestamp_ms: float = Field(default_factory=lambda: time.time() * 1000)


# ── 去中心化 Mesh 引擎 ────────────────────────────────────────


@dataclass
class DecentralizedMesh:
    """去中心化发现与组网引擎

    核心能力：
    - mDNS/DNS-SD 设备发现
    - 能力摘要广播
    - 基于信号强度 + 能力互补的自动组网
    - 网关选举（基于能力评分）
    - 拓扑感知与动态更新
    - 节点离线检测
    """

    agent_id: str
    agent_type: str = "gateway"
    port: int = 5353
    mesh_ttl: int = 5

    # 内部状态
    _topology: MeshTopology = field(default_factory=lambda: MeshTopology(node_id=""))
    _advertisements: dict[str, CapabilityAdvertisement] = field(default_factory=dict)
    _discovery_cache: dict[str, float] = field(default_factory=dict)  # agent_id → last_seen
    _heartbeat_interval_s: float = 2.0
    _offline_threshold_s: float = 10.0
    _max_hop: int = 4

    def __post_init__(self):
        self._topology.node_id = self.agent_id

    # ── 设备发现 ───────────────────────────────────────────

    def discover(self, broadcast_address: str = "224.0.0.251") -> list[str]:
        """执行一轮 mDNS 设备发现，返回新发现的 agent_id 列表

        实际部署时替换为 python-zeroconf / avahi 调用。
        当前为模拟实现：通过 _advertisements 缓存模拟发现过程。
        """
        now = time.time() * 1000
        new_ids: list[str] = []

        for aid, adv in list(self._advertisements.items()):
            if aid == self.agent_id:
                continue
            if (now - adv.timestamp_ms) > (self._offline_threshold_s * 1000):
                continue
            if aid not in self._discovery_cache:
                new_ids.append(aid)
            self._discovery_cache[aid] = now

        return new_ids

    def register_advertisement(self, adv: CapabilityAdvertisement):
        """注册收到的能力广播"""
        adv.timestamp_ms = time.time() * 1000
        self._advertisements[adv.agent_id] = adv

    # ── 能力广播 ───────────────────────────────────────────

    def broadcast_capability(self, capabilities: dict,
                             can_be_gateway: bool = False) -> CapabilityAdvertisement:
        """生成自身能力广播消息"""
        adv = CapabilityAdvertisement(
            agent_id=self.agent_id,
            agent_type=self.agent_type,
            capabilities=capabilities,
            mesh_support=True,
            can_be_gateway=can_be_gateway,
            ttl=self.mesh_ttl,
        )
        self._advertisements[self.agent_id] = adv
        return adv

    def receive_broadcast(self, adv: CapabilityAdvertisement) -> bool:
        """处理收到的广播消息，返回是否需要转发"""
        if adv.agent_id == self.agent_id:
            return False
        if adv.ttl <= 0:
            return False

        existing = self._advertisements.get(adv.agent_id)
        if existing and existing.timestamp_ms >= adv.timestamp_ms:
            return False

        adv.ttl -= 1
        self._advertisements[adv.agent_id] = adv
        return adv.ttl > 0

    # ── 自动组网 ───────────────────────────────────────────

    def form_mesh(self, max_neighbors: int = 50) -> MeshTopology:
        """基于信号强度和能力互补度自动组建 Mesh 网络"""
        now = time.time() * 1000
        candidates: list[tuple[float, str]] = []

        for aid, adv in self._advertisements.items():
            if aid == self.agent_id:
                continue
            age_ms = now - adv.timestamp_ms
            if age_ms > self._offline_threshold_s * 1000:
                continue

            # 综合评分 = 信号强度 * 0.4 + 能力匹配度 * 0.3 + 时效性 * 0.3
            signal = self._estimate_signal(aid)
            capability_score = self._capability_match_score(adv)
            freshness = max(0.0, 1.0 - age_ms / (self._offline_threshold_s * 1000))
            score = signal * 0.4 + capability_score * 0.3 + freshness * 0.3
            candidates.append((score, aid))

        # 选出 Top-K 邻居
        candidates.sort(key=lambda x: x[0], reverse=True)
        selected = candidates[:max_neighbors]

        new_neighbors: dict[str, NeighborInfo] = {}
        for score, aid in selected:
            adv = self._advertisements[aid]
            new_neighbors[aid] = NeighborInfo(
                agent_id=aid,
                agent_type=adv.agent_type,
                address=f"{aid}.local:{self.port}",
                capabilities_summary=adv.capabilities,
                signal_strength=self._estimate_signal(aid),
                hop_count=self._compute_hops(aid),
                last_seen_ms=adv.timestamp_ms,
                is_gateway=adv.can_be_gateway,
                mesh_role="gateway" if adv.can_be_gateway else "peer",
            )

        self._topology.neighbors = new_neighbors
        self._topology.mesh_size = len(new_neighbors) + 1
        self._topology.connected = len(new_neighbors) > 0
        self._topology.last_update_ms = now

        # 网关选举
        self._topology.gateway_id = self._elect_gateway()
        return self._topology

    # ── 网关选举 ───────────────────────────────────────────

    def _elect_gateway(self) -> str:
        """选举网关节点：优先选择具备外网通信能力的节点"""
        candidates: list[tuple[int, str]] = []

        # 自身评分
        my_score = self._gateway_score(self.agent_id, self.agent_type, {})
        candidates.append((my_score, self.agent_id))

        for aid, info in self._topology.neighbors.items():
            adv = self._advertisements.get(aid)
            if adv and adv.can_be_gateway:
                score = self._gateway_score(aid, info.agent_type,
                                            info.capabilities_summary)
                candidates.append((score, aid))

        candidates.sort(key=lambda x: x[0], reverse=True)
        if candidates:
            winner = candidates[0][1]
            # 更新邻居的 gateway 标记
            for info in self._topology.neighbors.values():
                info.is_gateway = (info.agent_id == winner)
            return winner
        return self.agent_id

    def _gateway_score(self, agent_id: str, agent_type: str,
                       capabilities: dict) -> int:
        """网关适用性评分"""
        score = 0
        if agent_type == "gateway":
            score += 10
        if capabilities.get("mesh_support"):
            score += 5
        if "wifi" in str(capabilities.get("connectivity", [])):
            score += 3
        if "ethernet" in str(capabilities.get("connectivity", [])):
            score += 5
        bandwidth = capabilities.get("bandwidth_kbps", 0)
        if isinstance(bandwidth, (int, float)) and bandwidth > 1000:
            score += 3
        # 自身默认 +2（稳定性加分）
        if agent_id == self.agent_id:
            score += 2
        return score

    # ── 拓扑感知 ───────────────────────────────────────────

    def get_topology(self) -> MeshTopology:
        """获取当前拓扑快照"""
        return self._topology

    def get_neighbor(self, agent_id: str) -> NeighborInfo | None:
        return self._topology.neighbors.get(agent_id)

    def get_all_peers(self) -> list[str]:
        """获取所有可达节点（含自身）"""
        return [self.agent_id] + list(self._topology.neighbors.keys())

    def find_by_type(self, agent_type: str) -> list[str]:
        """按类别查找可达节点"""
        result = []
        if self.agent_type == agent_type:
            result.append(self.agent_id)
        for aid, info in self._topology.neighbors.items():
            if info.agent_type == agent_type:
                result.append(aid)
        return result

    def check_offline_nodes(self) -> list[str]:
        """检测离线节点"""
        now = time.time() * 1000
        offline: list[str] = []
        for aid, last_seen in list(self._discovery_cache.items()):
            if (now - last_seen) > self._offline_threshold_s * 1000:
                offline.append(aid)
                self._discovery_cache.pop(aid, None)
                self._advertisements.pop(aid, None)
                self._topology.neighbors.pop(aid, None)
        if offline:
            self._topology.mesh_size = len(self._topology.neighbors) + 1
            self._topology.connected = len(self._topology.neighbors) > 0
            self._topology.last_update_ms = now
        return offline

    # ── 内部辅助 ───────────────────────────────────────────

    def _estimate_signal(self, agent_id: str) -> float:
        """估算信号强度 (0-1)，基于最近通信延迟模拟"""
        _ = agent_id
        return 0.7 + hash(agent_id) % 30 / 100.0  # 模拟: 0.7-1.0

    def _capability_match_score(self, adv: CapabilityAdvertisement) -> float:
        """计算能力互补匹配度"""
        my_caps = self._advertisements.get(self.agent_id)
        if not my_caps or not my_caps.capabilities:
            return 0.5
        # 能力维度重叠度
        my_keys = set(my_caps.capabilities.keys())
        their_keys = set(adv.capabilities.keys())
        if not my_keys:
            return 0.5
        overlap = len(my_keys & their_keys) / len(my_keys)
        return min(1.0, overlap)

    def _compute_hops(self, agent_id: str) -> int:
        """估算到指定节点的跳数"""
        _ = agent_id
        return 1  # 模拟：局域网上邻居均为 1 跳
