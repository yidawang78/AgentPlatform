import axios from "../request";

export type ResourceNodeType = "terminal" | "edge" | "cloud";
export type ResourceStatus = "online" | "busy" | "offline" | "maintenance";

export interface ManagedResource {
  id?: string;
  name: string;
  node_type: ResourceNodeType;
  device_type?: string;
  ip?: string;
  region?: string;
  status: ResourceStatus;
  capabilities?: string[];
  cpu_usage: number;
  gpu_usage: number;
  memory_usage: number;
  privacy_level: number;
  network_latency_ms: number;
  cache_keys?: string[];
  metadata?: Record<string, any>;
  last_seen?: string;
}

export interface DispatchTask {
  id?: string;
  name: string;
  description?: string;
  task_type?: string;
  urgency: number;
  privacy_level: number;
  required_capabilities?: string[];
  estimated_cpu: number;
  estimated_gpu: number;
  estimated_memory: number;
  prefer_cache_keys?: string[];
  payload?: Record<string, any>;
  status?: string;
}

export interface ComputeJob {
  id?: string;
  name: string;
  description?: string;
  required_cpu: number;
  required_gpu: number;
  required_memory: number;
  priority: number;
  payload?: Record<string, any>;
  status?: string;
}

export interface ScheduleChartItem {
  name: string;
  value: number;
}

export interface ScheduleLoadByType {
  name: ResourceNodeType | "unknown";
  cpu: number;
  gpu: number;
  memory: number;
}

export interface ScheduleAllocationByResource {
  resource_id: string;
  resource_name: string;
  value: number;
  allocated_cpu: number;
  allocated_gpu: number;
  allocated_memory: number;
}

export interface ScheduleSummary {
  total_resources: number;
  active_resources: number;
  scheduled_tasks: number;
  compute_jobs: number;
  avg_latency: number;
  avg_cpu_usage: number;
  avg_gpu_usage: number;
  resources_by_type?: ScheduleChartItem[];
  resources_by_status?: ScheduleChartItem[];
  avg_load_by_type?: ScheduleLoadByType[];
  tasks_by_status?: ScheduleChartItem[];
  compute_jobs_by_status?: ScheduleChartItem[];
  allocations_by_resource?: ScheduleAllocationByResource[];
}

export const scheduleApi = {
  summary: () => axios.get<ScheduleSummary, ScheduleSummary>("/api/v1/schedule/summary"),
  listResources: (params?: { keyword?: string; node_type?: string; status?: string }) =>
    axios.get("/api/v1/schedule/resources", { params }),
  createResource: (data: ManagedResource) => axios.post("/api/v1/schedule/resources", data),
  updateResource: (id: string, data: ManagedResource) => axios.put(`/api/v1/schedule/resources/${id}`, data),
  heartbeatResource: (id: string, data: Partial<ManagedResource>) =>
    axios.post(`/api/v1/schedule/resources/${id}/heartbeat`, data),
  deleteResource: (id: string) => axios.delete(`/api/v1/schedule/resources/${id}`),
  listTasks: (params?: { keyword?: string; status?: string }) => axios.get("/api/v1/schedule/tasks", { params }),
  createTask: (data: DispatchTask) => axios.post("/api/v1/schedule/tasks", data),
  dispatchTask: (id: string) => axios.post(`/api/v1/schedule/tasks/${id}/dispatch`),
  getTask: (id: string) => axios.get(`/api/v1/schedule/tasks/${id}`),
  cancelTask: (id: string) => axios.post(`/api/v1/schedule/tasks/${id}/cancel`),
  listComputeJobs: (params?: { keyword?: string; status?: string }) =>
    axios.get("/api/v1/schedule/compute/jobs", { params }),
  createComputeJob: (data: ComputeJob) => axios.post("/api/v1/schedule/compute/jobs", data),
  allocateCompute: (id: string) => axios.post(`/api/v1/schedule/compute/jobs/${id}/allocate`),
  listAllocations: (params?: { job_id?: string }) => axios.get("/api/v1/schedule/compute/allocations", { params }),
};
