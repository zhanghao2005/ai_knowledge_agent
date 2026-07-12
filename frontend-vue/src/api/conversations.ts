import http from "./request";
import type { APIResponse, Conversation } from "./types";

export async function listConversations(): Promise<Conversation[]> {
  const res = await http.get<APIResponse<Conversation[]>>("/conversations");
  return res.data.data;
}

export async function createConversation(title?: string): Promise<Conversation> {
  const res = await http.post<APIResponse<Conversation>>("/conversations", {
    title: title || null,
  });
  return res.data.data;
}

export async function getConversation(id: string): Promise<Conversation> {
  const res = await http.get<APIResponse<Conversation>>(`/conversations/${id}`);
  return res.data.data;
}

export async function deleteConversation(id: string): Promise<void> {
  await http.delete(`/conversations/${id}`);
}

// SSE 流式聊天 — 返回 ReadableStream reader
export async function chatStream(
  convId: string,
  query: string,
  kbIds?: string[],
  signal?: AbortSignal
): Promise<ReadableStreamDefaultReader<Uint8Array>> {
  const token = sessionStorage.getItem("ai_agent_access_token") || "";
  const body: Record<string, unknown> = { query, top_k: 5 };
  if (kbIds && kbIds.length > 0) body.kb_ids = kbIds;
  const resp = await fetch(`/api/v1/conversations/${convId}/chat/stream`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify(body),
    signal,
  });

  if (resp.status === 401) {
    throw new Error("登录已过期");
  }
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ message: "请求失败" }));
    throw new Error(err.message || "请求失败");
  }

  return resp.body!.getReader();
}
