import http from "./request";
import type { APIResponse, User, Department, ConversationSummary, ConversationDetail } from "./types";

// 用户
export async function listUsers(): Promise<User[]> {
  const res = await http.get<APIResponse<User[]>>("/admin/users");
  return res.data.data;
}

export async function updateUserRole(
  userId: string,
  role: string,
  departmentId?: string
): Promise<{ id: string; username: string; role: string; department_id: string | null }> {
  let url = `/admin/users/${userId}/role?role=${encodeURIComponent(role)}`;
  if (departmentId) url += `&department_id=${encodeURIComponent(departmentId)}`;
  const res = await http.put<APIResponse<{ id: string; username: string; role: string; department_id: string | null }>>(url);
  return res.data.data;
}

export async function updateUserDepartment(
  userId: string,
  departmentId: string
): Promise<void> {
  await http.put(
    `/admin/users/${userId}/department?department_id=${encodeURIComponent(departmentId)}`
  );
}

export async function toggleUserActive(userId: string): Promise<void> {
  await http.put(`/admin/users/${userId}/toggle-active`);
}

// 部门
export async function listDepartments(): Promise<Department[]> {
  const res = await http.get<APIResponse<Department[]>>("/admin/departments");
  return res.data.data;
}

export async function createDepartment(
  name: string,
  parentId?: string
): Promise<Department> {
  let url = `/admin/departments?name=${encodeURIComponent(name)}`;
  if (parentId) url += `&parent_id=${encodeURIComponent(parentId)}`;
  const res = await http.post<APIResponse<Department>>(url);
  return res.data.data;
}

// 对话查看（管理员/部门管理员）
export async function listUserConversations(
  userId: string
): Promise<ConversationSummary[]> {
  const res = await http.get<APIResponse<ConversationSummary[]>>(
    `/admin/conversations?user_id=${encodeURIComponent(userId)}`
  );
  return res.data.data;
}

export async function getConversationDetail(
  convId: string
): Promise<ConversationDetail> {
  const res = await http.get<APIResponse<ConversationDetail>>(
    `/admin/conversations/${convId}`
  );
  return res.data.data;
}
