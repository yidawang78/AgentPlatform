import { scheduleApi, DispatchTask } from "@/controllers/API/schedule";
import { Plus, Search, Send } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

const emptyTask: DispatchTask = {
  name: "",
  description: "",
  task_type: "inference",
  urgency: 3,
  privacy_level: 1,
  required_capabilities: [],
  estimated_cpu: 10,
  estimated_gpu: 0,
  estimated_memory: 10,
  prefer_cache_keys: [],
};

export default function TaskDispatchPage() {
  const [tasks, setTasks] = useState<DispatchTask[]>([]);
  const [keyword, setKeyword] = useState("");
  const [form, setForm] = useState(emptyTask);
  const [showForm, setShowForm] = useState(false);
  const [dispatchResult, setDispatchResult] = useState<any>(null);

  const load = () => scheduleApi.listTasks().then(setTasks);
  useEffect(() => { load(); }, []);
  const filtered = useMemo(() => tasks.filter((item) => `${item.name} ${item.description}`.toLowerCase().includes(keyword.toLowerCase())), [tasks, keyword]);

  const create = async () => {
    const task: any = await scheduleApi.createTask({
      ...form,
      required_capabilities: splitList(form.required_capabilities as any),
      prefer_cache_keys: splitList(form.prefer_cache_keys as any),
    });
    const result = await scheduleApi.dispatchTask(task.id);
    setDispatchResult(result);
    setShowForm(false);
    setForm(emptyTask);
    load();
  };

  const dispatch = async (task: DispatchTask) => {
    const result = await scheduleApi.dispatchTask(task.id);
    setDispatchResult(result);
    load();
  };

  return (
    <div className="schedule-night-surface h-full w-full p-6 overflow-auto bg-[#f5f7fa]">
      <div className="flex justify-between mb-5">
        <div>
          <h1 className="text-xl font-bold">任务调度</h1>
          <p className="text-sm text-gray-500 mt-1">按隐私、资源、网络、缓存和紧急度动态选择端/边/云执行节点</p>
        </div>
        <button className="flex items-center gap-2 px-4 py-2 bg-orange-600 text-white rounded-md text-sm" onClick={() => setShowForm(true)}><Plus className="w-4 h-4" />新建任务</button>
      </div>

      {showForm && <div className="bg-white rounded-lg border p-4 mb-5">
        <div className="grid grid-cols-4 gap-3">
          <input className="border rounded-md px-3 py-2 text-sm" placeholder="任务名称" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input className="border rounded-md px-3 py-2 text-sm" placeholder="能力标签，逗号分隔" value={(form.required_capabilities || []).join(",")} onChange={(e) => setForm({ ...form, required_capabilities: e.target.value.split(",") })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="紧急度 1-5" value={form.urgency} onChange={(e) => setForm({ ...form, urgency: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="隐私等级 1-5" value={form.privacy_level} onChange={(e) => setForm({ ...form, privacy_level: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="CPU 需求" value={form.estimated_cpu} onChange={(e) => setForm({ ...form, estimated_cpu: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="GPU 需求" value={form.estimated_gpu} onChange={(e) => setForm({ ...form, estimated_gpu: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="内存需求" value={form.estimated_memory} onChange={(e) => setForm({ ...form, estimated_memory: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" placeholder="缓存 Key，逗号分隔" value={(form.prefer_cache_keys || []).join(",")} onChange={(e) => setForm({ ...form, prefer_cache_keys: e.target.value.split(",") })} />
        </div>
        <textarea className="border rounded-md px-3 py-2 text-sm w-full mt-3" placeholder="任务描述" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <div className="flex justify-end gap-2 mt-4"><button className="px-4 py-2 text-sm border rounded-md" onClick={() => setShowForm(false)}>取消</button><button className="px-4 py-2 text-sm bg-orange-600 text-white rounded-md" disabled={!form.name} onClick={create}>创建并调度</button></div>
      </div>}

      {dispatchResult?.run && <div className="bg-green-50 border border-green-100 text-green-800 rounded-lg p-4 mb-5 text-sm">最近调度：{dispatchResult.task.name} {"->"} {dispatchResult.run.resource_name}，评分 {dispatchResult.run.score}</div>}

      <div className="bg-white rounded-lg shadow-sm">
        <div className="p-4 border-b relative"><Search className="w-4 h-4 absolute left-7 top-1/2 -translate-y-1/2 text-gray-400" /><input className="pl-10 pr-4 py-2 w-72 border rounded-md text-sm" placeholder="搜索任务" value={keyword} onChange={(e) => setKeyword(e.target.value)} /></div>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-xs text-gray-500 border-b"><th className="px-4 py-3">任务</th><th className="px-4 py-3">紧急/隐私</th><th className="px-4 py-3">资源需求</th><th className="px-4 py-3">能力</th><th className="px-4 py-3">状态</th><th className="px-4 py-3">操作</th></tr></thead>
          <tbody>{filtered.map((task) => <tr key={task.id} className="border-b last:border-b-0 hover:bg-gray-50"><td className="px-4 py-3"><p className="font-medium">{task.name}</p><p className="text-gray-500">{task.description}</p></td><td className="px-4 py-3">U{task.urgency} / L{task.privacy_level}</td><td className="px-4 py-3">CPU {task.estimated_cpu} / GPU {task.estimated_gpu} / MEM {task.estimated_memory}</td><td className="px-4 py-3">{task.required_capabilities?.join("、") || "-"}</td><td className="px-4 py-3">{task.status || "pending"}</td><td className="px-4 py-3"><button className="text-orange-600 flex items-center gap-1" onClick={() => dispatch(task)}><Send className="w-4 h-4" />调度</button></td></tr>)}</tbody>
        </table>
      </div>
    </div>
  );
}

function splitList(value: string[] | string) {
  return Array.isArray(value) ? value.map((item) => String(item).trim()).filter(Boolean) : String(value).split(",").map((item) => item.trim()).filter(Boolean);
}
