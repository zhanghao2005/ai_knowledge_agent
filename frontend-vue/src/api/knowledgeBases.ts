import http from "./request";
import type { APIResponse, KnowledgeBase } from "./types";

export async function listKnowledgeBases(): Promise<KnowledgeBase[]> {
  const res = await http.get<APIResponse<KnowledgeBase[]>>("/knowledge-bases");
  return res.data.data;
}

export async function createKnowledgeBase(
  data: Partial<KnowledgeBase> & { name: string }
): Promise<KnowledgeBase> {
  const res = await http.post<APIResponse<KnowledgeBase>>("/knowledge-bases", {
    name: data.name,
    description: data.description || null,
    embedding_model: data.embedding_model || "text-embedding-3-small",
    chunk_size: data.chunk_size || 1000,
    chunk_overlap: data.chunk_overlap || 200,
  });
  return res.data.data;
}

export async function updateKnowledgeBase(
  id: string,
  data: Partial<KnowledgeBase>
): Promise<KnowledgeBase> {
  const res = await http.put<APIResponse<KnowledgeBase>>(
    `/knowledge-bases/${id}`,
    data
  );
  return res.data.data;
}

export async function deleteKnowledgeBase(id: string): Promise<void> {
  await http.delete(`/knowledge-bases/${id}`);
}
