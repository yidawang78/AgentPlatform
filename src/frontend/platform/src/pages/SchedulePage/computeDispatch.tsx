import { scheduleApi, ComputeJob } from "@/controllers/API/schedule";
import { Cpu, Plus, Zap } from "lucide-react";
import { useEffect, useState } from "react";

const emptyJob: ComputeJob = {
  name: "",
  description: "",
  required_cpu: 20,
  required_gpu: 10,
  required_memory: 20,
  priority: 3,
};

export default function ComputeDispatchPage() {
  const [jobs, setJobs] = useState<ComputeJob[]>([]);
  const [allocations, setAllocations] = useState<any[]>([]);
  const [form, setForm] = useState(emptyJob);
  const [showForm, setShowForm] = useState(false);

  const load = () => {
    scheduleApi.listComputeJobs().then(setJobs);
    scheduleApi.listAllocations().then(setAllocations);
  };
  useEffect(() => { load(); }, []);

  const create = async () => {
    const job: any = await scheduleApi.createComputeJob(form);
    await scheduleApi.allocateCompute(job.id);
    setShowForm(false);
    setForm(emptyJob);
    load();
  };

  return (
    <div className="schedule-night-surface h-full w-full p-6 overflow-auto bg-[#f5f7fa]">
      <div className="flex justify-between mb-5">
        <div>
          <h1 className="text-xl font-bold">算力调度</h1>
          <p className="text-sm text-gray-500 mt-1">面向训练、批处理和高算力推理任务分配 CPU/GPU/内存资源</p>
        </div>
        <button className="flex items-center gap-2 px-4 py-2 bg-orange-600 text-white rounded-md text-sm" onClick={() => setShowForm(true)}><Plus className="w-4 h-4" />新建算力任务</button>
      </div>

      <div className="grid grid-cols-3 gap-4 mb-6">
        <Stat icon={<Cpu className="w-5 h-5 text-orange-600" />} label="算力任务" value={jobs.length} />
        <Stat icon={<Zap className="w-5 h-5 text-purple-600" />} label="分配记录" value={allocations.length} />
        <Stat icon={<Cpu className="w-5 h-5 text-green-600" />} label="GPU 需求总量" value={jobs.reduce((sum, item) => sum + item.required_gpu, 0)} />
      </div>

      {showForm && <div className="bg-white rounded-lg border p-4 mb-5">
        <div className="grid grid-cols-5 gap-3">
          <input className="border rounded-md px-3 py-2 text-sm" placeholder="任务名称" value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="CPU" value={form.required_cpu} onChange={(e) => setForm({ ...form, required_cpu: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="GPU" value={form.required_gpu} onChange={(e) => setForm({ ...form, required_gpu: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="内存" value={form.required_memory} onChange={(e) => setForm({ ...form, required_memory: Number(e.target.value) })} />
          <input className="border rounded-md px-3 py-2 text-sm" type="number" placeholder="优先级" value={form.priority} onChange={(e) => setForm({ ...form, priority: Number(e.target.value) })} />
        </div>
        <textarea className="border rounded-md px-3 py-2 text-sm w-full mt-3" placeholder="任务描述" value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
        <div className="flex justify-end gap-2 mt-4"><button className="px-4 py-2 text-sm border rounded-md" onClick={() => setShowForm(false)}>取消</button><button className="px-4 py-2 text-sm bg-orange-600 text-white rounded-md" disabled={!form.name} onClick={create}>创建并分配</button></div>
      </div>}

      <div className="grid grid-cols-2 gap-4">
        <section className="bg-white rounded-lg shadow-sm">
          <h3 className="font-semibold p-4 border-b">算力任务</h3>
          <table className="w-full text-sm"><thead><tr className="text-left text-xs text-gray-500 border-b"><th className="px-4 py-3">任务</th><th className="px-4 py-3">资源需求</th><th className="px-4 py-3">状态</th></tr></thead><tbody>{jobs.map((job) => <tr key={job.id} className="border-b last:border-b-0"><td className="px-4 py-3"><p className="font-medium">{job.name}</p><p className="text-gray-500">{job.description}</p></td><td className="px-4 py-3">CPU {job.required_cpu} / GPU {job.required_gpu} / MEM {job.required_memory}</td><td className="px-4 py-3">{job.status || "pending"}</td></tr>)}</tbody></table>
        </section>
        <section className="bg-white rounded-lg shadow-sm">
          <h3 className="font-semibold p-4 border-b">分配记录</h3>
          <table className="w-full text-sm"><thead><tr className="text-left text-xs text-gray-500 border-b"><th className="px-4 py-3">任务ID</th><th className="px-4 py-3">资源ID</th><th className="px-4 py-3">分配</th><th className="px-4 py-3">策略</th></tr></thead><tbody>{allocations.map((item) => <tr key={item.id} className="border-b last:border-b-0"><td className="px-4 py-3">{item.job_id}</td><td className="px-4 py-3">{item.resource_id}</td><td className="px-4 py-3">CPU {item.allocated_cpu} / GPU {item.allocated_gpu}</td><td className="px-4 py-3">{item.strategy}</td></tr>)}</tbody></table>
        </section>
      </div>
    </div>
  );
}

function Stat({ icon, label, value }: { icon: React.ReactNode; label: string; value: React.ReactNode }) {
  return <div className="bg-white rounded-lg p-4 shadow-sm flex items-center gap-4"><div className="w-10 h-10 bg-gray-50 rounded-md flex items-center justify-center">{icon}</div><div><p className="text-sm text-gray-500">{label}</p><p className="text-xl font-bold">{value}</p></div></div>;
}
