import { scheduleApi, ManagedResource } from "@/controllers/API/schedule";
import { Cpu, Plus, RefreshCw, Search, Server, Wifi } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

const emptyResource: ManagedResource = {
  name: "",
  node_type: "edge",
  device_type: "",
  ip: "",
  region: "",
  status: "online",
  capabilities: [],
  cpu_usage: 0,
  gpu_usage: 0,
  memory_usage: 0,
  privacy_level: 1,
  network_latency_ms: 20,
  cache_keys: [],
};

const typeNames = { terminal: "终端设备", edge: "边缘节点", cloud: "云端节点" };
const statusNames = { online: "在线", busy: "繁忙", offline: "离线", maintenance: "维护中" };

export default function ResourcePage() {
  const [resources, setResources] = useState<ManagedResource[]>([]);
  const [searchText, setSearchText] = useState("");
  const [nodeType, setNodeType] = useState("all");
  const [form, setForm] = useState<ManagedResource>(emptyResource);
  const [showForm, setShowForm] = useState(false);

  const load = () => scheduleApi.listResources().then(setResources);

  useEffect(() => {
    load();
  }, []);

  const filtered = useMemo(() => resources.filter((item) => {
    const matchedText = `${item.name} ${item.ip} ${item.region}`.toLowerCase().includes(searchText.toLowerCase());
    const matchedType = nodeType === "all" || item.node_type === nodeType;
    return matchedText && matchedType;
  }), [resources, searchText, nodeType]);

  const onlineCount = resources.filter((item) => ["online", "busy"].includes(item.status)).length;
  const avgCpu = resources.length ? Math.round(resources.reduce((sum, item) => sum + item.cpu_usage, 0) / resources.length) : 0;
  const networkHealth = onlineCount >= resources.length * 0.6 ? "良好" : onlineCount ? "一般" : "无在线节点";

  const submit = async () => {
    await scheduleApi.createResource({
      ...form,
      capabilities: splitList(form.capabilities as any),
      cache_keys: splitList(form.cache_keys as any),
    });
    setShowForm(false);
    setForm(emptyResource);
    load();
  };

  return (
    <div className="schedule-night-surface h-full w-full p-6 overflow-auto bg-[#f5f7fa]">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h1 className="text-xl font-bold text-gray-900">资源纳管</h1>
          <p className="text-sm text-gray-500 mt-1">统一管理终端、边缘和云端节点，供任务调度与算力调度使用</p>
        </div>
        <div className="flex gap-3">
          <button className="flex items-center gap-2 px-4 py-2 border border-gray-300 rounded-md bg-white hover:bg-gray-50 text-sm text-gray-700" onClick={load}>
            <RefreshCw className="w-4 h-4" />同步
          </button>
          <button className="flex items-center gap-2 px-4 py-2 bg-orange-600 text-white rounded-md hover:bg-orange-700 text-sm" onClick={() => setShowForm(true)}>
            <Plus className="w-4 h-4" />添加节点
          </button>
        </div>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <Stat icon={<Server className="w-5 h-5 text-orange-600" />} label="节点总数" value={resources.length} />
        <Stat icon={<Cpu className="w-5 h-5 text-purple-600" />} label="平均 CPU 负载" value={`${avgCpu}%`} />
        <Stat icon={<Wifi className="w-5 h-5 text-green-600" />} label="网络健康" value={networkHealth} />
      </div>

      {showForm && (
        <div className="bg-white rounded-lg border p-4 mb-5">
          <div className="grid grid-cols-4 gap-3">
            <input className="border rounded-md px-3 py-2 text-sm" placeholder="节点名称" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
            <select className="border rounded-md px-3 py-2 text-sm" value={form.node_type} onChange={(e) => setForm({ ...form, node_type: e.target.value as any })}>
              <option value="terminal">终端设备</option>
              <option value="edge">边缘节点</option>
              <option value="cloud">云端节点</option>
            </select>
            <input className="border rounded-md px-3 py-2 text-sm" placeholder="IP 地址" value={form.ip} onChange={(e) => setForm({ ...form, ip: e.target.value })} />
            <input className="border rounded-md px-3 py-2 text-sm" placeholder="区域" value={form.region} onChange={(e) => setForm({ ...form, region: e.target.value })} />
            <input className="border rounded-md px-3 py-2 text-sm" placeholder="能力标签，逗号分隔" value={(form.capabilities || []).join(",")} onChange={(e) => setForm({ ...form, capabilities: e.target.value.split(",") })} />
            <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="CPU 使用率" value={form.cpu_usage} onChange={(e) => setForm({ ...form, cpu_usage: Number(e.target.value) })} />
            <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="GPU 使用率" value={form.gpu_usage} onChange={(e) => setForm({ ...form, gpu_usage: Number(e.target.value) })} />
            <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="隐私等级 1-5" value={form.privacy_level} onChange={(e) => setForm({ ...form, privacy_level: Number(e.target.value) })} />
          </div>
          <div className="flex justify-end gap-2 mt-4">
            <button className="px-4 py-2 text-sm border rounded-md" onClick={() => setShowForm(false)}>取消</button>
            <button className="px-4 py-2 text-sm bg-orange-600 text-white rounded-md disabled:opacity-50" disabled={!form.name} onClick={submit}>保存</button>
          </div>
        </div>
      )}

      <div className="bg-white rounded-lg shadow-sm">
        <div className="p-4 flex justify-between items-center border-b">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-gray-400" />
            <input className="pl-10 pr-4 py-2 w-64 border rounded-md text-sm" placeholder="按名称、IP 或区域搜索" value={searchText} onChange={(e) => setSearchText(e.target.value)} />
          </div>
          <select className="px-3 py-2 border rounded-md text-sm bg-white" value={nodeType} onChange={(e) => setNodeType(e.target.value)}>
            <option value="all">全部类型</option>
            <option value="terminal">终端设备</option>
            <option value="edge">边缘节点</option>
            <option value="cloud">云端节点</option>
          </select>
        </div>
        <table className="w-full">
          <thead>
            <tr className="text-left text-xs font-semibold text-gray-500 border-b">
              <th className="px-6 py-4">节点名称</th>
              <th className="px-6 py-4">类型</th>
              <th className="px-6 py-4">状态</th>
              <th className="px-6 py-4">资源</th>
              <th className="px-6 py-4">隐私/延迟</th>
              <th className="px-6 py-4">能力</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((node) => (
              <tr key={node.id} className="border-b last:border-b-0 hover:bg-gray-50">
                <td className="px-6 py-4"><p className="font-medium">{node.name}</p><p className="text-sm text-gray-500">{node.ip || "-"}</p></td>
                <td className="px-6 py-4">{typeNames[node.node_type]}</td>
                <td className="px-6 py-4"><span className="px-2 py-1 rounded-full bg-green-50 text-green-700 text-xs">{statusNames[node.status]}</span></td>
                <td className="px-6 py-4 text-sm">CPU {node.cpu_usage}% / GPU {node.gpu_usage}% / MEM {node.memory_usage}%</td>
                <td className="px-6 py-4 text-sm">L{node.privacy_level} / {node.network_latency_ms}ms</td>
                <td className="px-6 py-4 text-sm">{node.capabilities?.join("、") || "-"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function Stat({ icon, label, value }: { icon: React.ReactNode; label: string; value: React.ReactNode }) {
  return <div className="bg-white rounded-lg p-4 shadow-sm flex items-center gap-4"><div className="w-10 h-10 bg-gray-50 rounded-md flex items-center justify-center">{icon}</div><div><p className="text-sm text-gray-500">{label}</p><p className="text-xl font-bold">{value}</p></div></div>;
}

function splitList(value: string[] | string) {
  return Array.isArray(value) ? value.map((item) => String(item).trim()).filter(Boolean) : String(value).split(",").map((item) => item.trim()).filter(Boolean);
}
