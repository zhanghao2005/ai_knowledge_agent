import http from "./request";
import type { APIResponse, Document } from "./types";

export async function listDocuments(kbId: string): Promise<Document[]> {
  const res = await http.get<APIResponse<Document[]>>("/documents", {
    params: { kb_id: kbId },
  });
  return res.data.data;
}

export async function deleteDocument(id: string): Promise<void> {
  await http.delete(`/documents/${id}`);
}

export async function uploadDocument(
  kbId: string,
  file: File
): Promise<Document> {
  const formData = new FormData();
  formData.append("file", file);

  const token = sessionStorage.getItem("ai_agent_access_token") || "";
  const resp = await fetch(
    `/api/v1/documents/upload?kb_id=${encodeURIComponent(kbId)}`,
    {
      method: "POST",
      headers: { Authorization: `Bearer ${token}` },
      body: formData,
    }
  );

  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ message: "上传失败" }));
    throw new Error(err.message || "上传失败");
  }

  const body: APIResponse<Document> = await resp.json();
  if (body.code !== 0) throw new Error(body.message || "上传失败");
  return body.data;
}
