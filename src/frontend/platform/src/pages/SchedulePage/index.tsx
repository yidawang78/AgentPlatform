import { scheduleApi, ScheduleChartItem, ScheduleSummary } from "@/controllers/API/schedule";
import { Activity, Cpu, Layers, Server } from "lucide-react";
import { ReactNode, useEffect, useMemo, useState } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

const emptyStats: ScheduleSummary = {
  total_resources: 0,
  active_resources: 0,
  scheduled_tasks: 0,
  compute_jobs: 0,
  avg_latency: 0,
  avg_cpu_usage: 0,
  avg_gpu_usage: 0,
  resources_by_type: [],
  resources_by_status: [],
  avg_load_by_type: [],
  tasks_by_status: [],
  compute_jobs_by_status: [],
  allocations_by_resource: [],
};

const chartColors = ["#f97316", "#2563eb", "#16a34a", "#9333ea", "#dc2626", "#64748b"];
const typeNames: Record<string, string> = { terminal: "终端", edge: "边缘", cloud: "云端", unknown: "未知" };
const statusNames: Record<string, string> = {
  online: "在线",
  busy: "繁忙",
  offline: "离线",
  maintenance: "维护中",
  pending: "待调度",
  dispatched: "已调度",
  running: "运行中",
  completed: "已完成",
  failed: "失败",
  canceled: "已取消",
  unknown: "未知",
};

export default function SchedulePage() {
  const [stats, setStats] = useState<ScheduleSummary>(emptyStats);

  useEffect(() => {
    scheduleApi.summary().then((data) => setStats({ ...emptyStats, ...data }));
  }, []);

  const resourceTypeData = useMemo(
    () => normalizeChartItems(stats.resources_by_type, typeNames),
    [stats.resources_by_type],
  );
  const resourceStatusData = useMemo(
    () => normalizeChartItems(stats.resources_by_status, statusNames),
    [stats.resources_by_status],
  );
  const taskStatusData = useMemo(
    () => normalizeChartItems(stats.tasks_by_status, statusNames),
    [stats.tasks_by_status],
  );
  const computeStatusData = useMemo(
    () => normalizeChartItems(stats.compute_jobs_by_status, statusNames),
    [stats.compute_jobs_by_status],
  );
  const loadData = useMemo(
    () => (stats.avg_load_by_type || []).map((item) => ({ ...item, name: typeNames[item.name] || item.name })),
    [stats.avg_load_by_type],
  );
  const allocationData = useMemo(
    () => (stats.allocations_by_resource || []).map((item) => ({
      ...item,
      name: item.resource_name || item.resource_id,
    })),
    [stats.allocations_by_resource],
  );

  return (
    <div className="schedule-night-surface h-full w-full overflow-auto bg-[#f5f7fa] p-6">
      <div className="mb-6 grid grid-cols-1 gap-4 md:grid-cols-2 xl:grid-cols-4">
        <Stat icon={<Cpu className="h-5 w-5 text-orange-600" />} label="平均 CPU 负载" value={`${stats.avg_cpu_usage}%`} />
        <Stat icon={<Server className="h-5 w-5 text-blue-600" />} label="活跃节点" value={`${stats.active_resources}/${stats.total_resources}`} />
        <Stat icon={<Layers className="h-5 w-5 text-emerald-600" />} label="调度任务" value={stats.scheduled_tasks} />
        <Stat icon={<Activity className="h-5 w-5 text-rose-600" />} label="平均延迟" value={`${stats.avg_latency}ms`} />
      </div>

      <div className="grid grid-cols-1 gap-4 xl:grid-cols-3">
        <ChartPanel title="资源类型分布">
          {resourceTypeData.length ? (
            <ResponsiveContainer width="100%" height={260}>
              <PieChart>
                <Pie data={resourceTypeData} dataKey="value" nameKey="name" innerRadius={58} outerRadius={92} paddingAngle={3}>
                  {resourceTypeData.map((item, index) => (
                    <Cell key={item.name} fill={chartColors[index % chartColors.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          ) : <EmptyChart />}
        </ChartPanel>

        <ChartPanel title="节点状态">
          {resourceStatusData.length ? (
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={resourceStatusData} margin={{ top: 12, right: 12, left: -18, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" name="节点数" radius={[6, 6, 0, 0]} fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          ) : <EmptyChart />}
        </ChartPanel>

        <ChartPanel title="任务状态">
          {taskStatusData.length || computeStatusData.length ? (
            <div className="grid h-[260px] grid-cols-1 gap-3 lg:grid-cols-2 xl:grid-cols-1 2xl:grid-cols-2">
              <MiniStatusChart title="任务调度" data={taskStatusData} color="#f97316" />
              <MiniStatusChart title="算力任务" data={computeStatusData} color="#16a34a" />
            </div>
          ) : <EmptyChart />}
        </ChartPanel>
      </div>

      <div className="mt-4 grid grid-cols-1 gap-4 xl:grid-cols-5">
        <section className="rounded-lg bg-white p-5 shadow-sm xl:col-span-3">
          <h3 className="mb-4 text-base font-semibold text-gray-800">资源负载对比</h3>
          {loadData.length ? (
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={loadData} margin={{ top: 12, right: 16, left: -12, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="name" />
                <YAxis unit="%" />
                <Tooltip />
                <Legend />
                <Bar dataKey="cpu" name="CPU" radius={[5, 5, 0, 0]} fill="#f97316" />
                <Bar dataKey="gpu" name="GPU" radius={[5, 5, 0, 0]} fill="#9333ea" />
                <Bar dataKey="memory" name="内存" radius={[5, 5, 0, 0]} fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          ) : <EmptyChart height="h-[320px]" />}
        </section>

        <section className="rounded-lg bg-white p-5 shadow-sm xl:col-span-2">
          <h3 className="mb-4 text-base font-semibold text-gray-800">算力分配</h3>
          {allocationData.length ? (
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={allocationData} layout="vertical" margin={{ top: 12, right: 18, left: 32, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" horizontal={false} />
                <XAxis type="number" />
                <YAxis type="category" dataKey="name" width={92} />
                <Tooltip />
                <Legend />
                <Bar dataKey="allocated_cpu" name="CPU" radius={[0, 5, 5, 0]} fill="#f97316" />
                <Bar dataKey="allocated_gpu" name="GPU" radius={[0, 5, 5, 0]} fill="#9333ea" />
                <Bar dataKey="allocated_memory" name="内存" radius={[0, 5, 5, 0]} fill="#2563eb" />
              </BarChart>
            </ResponsiveContainer>
          ) : <EmptyChart height="h-[320px]" />}
        </section>
      </div>
    </div>
  );
}

function normalizeChartItems(items: ScheduleChartItem[] = [], labels: Record<string, string>) {
  return items
    .filter((item) => Number(item.value) > 0)
    .map((item) => ({
      ...item,
      name: labels[item.name] || item.name,
      value: Number(item.value) || 0,
    }));
}

function Stat({ icon, label, value }: { icon: ReactNode; label: string; value: ReactNode }) {
  return (
    <div className="rounded-lg bg-white p-4 shadow-sm">
      <div className="flex h-10 w-10 items-center justify-center rounded-md bg-gray-50">{icon}</div>
      <p className="mt-3 text-sm text-gray-500">{label}</p>
      <p className="mt-1 text-xl font-bold text-gray-900">{value}</p>
    </div>
  );
}

function ChartPanel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-lg bg-white p-5 shadow-sm">
      <h3 className="mb-4 text-base font-semibold text-gray-800">{title}</h3>
      {children}
    </section>
  );
}

function MiniStatusChart({ title, data, color }: { title: string; data: ScheduleChartItem[]; color: string }) {
  return (
    <div className="min-h-0">
      <p className="mb-2 text-sm font-medium text-gray-600">{title}</p>
      {data.length ? (
        <ResponsiveContainer width="100%" height={108}>
          <BarChart data={data} margin={{ top: 4, right: 8, left: -24, bottom: 0 }}>
            <XAxis dataKey="name" tick={{ fontSize: 12 }} />
            <YAxis allowDecimals={false} tick={{ fontSize: 12 }} />
            <Tooltip />
            <Bar dataKey="value" name="数量" radius={[5, 5, 0, 0]} fill={color} />
          </BarChart>
        </ResponsiveContainer>
      ) : (
        <div className="flex h-[108px] items-center justify-center rounded-md bg-gray-50 text-sm text-gray-400">暂无数据</div>
      )}
    </div>
  );
}

function EmptyChart({ height = "h-[260px]" }: { height?: string }) {
  return <div className={`flex ${height} items-center justify-center rounded-md bg-gray-50 text-sm text-gray-400`}>暂无数据</div>;
}
