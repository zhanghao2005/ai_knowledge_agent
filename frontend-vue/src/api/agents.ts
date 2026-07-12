import http from "./request";
import type { APIResponse, AgentConfig } from "./types";

export async function listAgents(): Promise<AgentConfig[]> {
  const res = await http.get<APIResponse<AgentConfig[]>>("/agents");
  return res.data.data;
}

export async function createAgent(
  data: Partial<AgentConfig> & { name: string; agent_type: string }
): Promise<AgentConfig> {
  const res = await http.post<APIResponse<AgentConfig>>("/agents", {
    name: data.name,
    agent_type: data.agent_type,
    model: data.model || "qwen3.7-max",
    system_prompt: data.system_prompt || null,
    tools: data.tools || [],
    is_active: data.is_active ?? true,
  });
  return res.data.data;
}

export async function updateAgent(
  id: string,
  data: Partial<AgentConfig>
): Promise<AgentConfig> {
  const res = await http.put<APIResponse<AgentConfig>>(
    `/agents/${id}`,
    data
  );
  return res.data.data;
}

export async function deleteAgent(id: string): Promise<void> {
  await http.delete(`/agents/${id}`);
}
