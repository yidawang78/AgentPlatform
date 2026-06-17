import axios from "../request";

export interface SkillToolPayload {
  name: string;
  description?: string;
  source_app_id: string;
  source_app_type: "workflow" | "assistant";
  input_schema?: Record<string, any>;
  enabled?: boolean;
}

export const skillToolApi = {
  list: () => axios.get("/api/v1/tools/skill"),
  sources: (keyword?: string) => axios.get("/api/v1/tools/skill/sources", { params: { keyword } }),
  create: (data: SkillToolPayload) => axios.post("/api/v1/tools/skill", data),
  update: (id: number, data: SkillToolPayload) => axios.put(`/api/v1/tools/skill/${id}`, data),
  execute: (id: number, request_params: Record<string, any>) =>
    axios.post(`/api/v1/tools/skill/${id}/execute`, request_params),
};
