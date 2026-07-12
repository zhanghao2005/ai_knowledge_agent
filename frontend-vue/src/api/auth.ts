import http from "./request";
import type { APIResponse, TokenData, User } from "./types";

export async function login(
  username: string,
  password: string
): Promise<TokenData> {
  const res = await http.post<APIResponse<TokenData>>("/auth/login", {
    username,
    password,
  });
  return res.data.data;
}

export async function register(data: {
  username: string;
  password: string;
  department_id: string;
}): Promise<User> {
  const res = await http.post<APIResponse<User>>("/auth/register", data);
  return res.data.data;
}

export async function getMe(): Promise<User> {
  const res = await http.get<APIResponse<User>>("/auth/me");
  return res.data.data;
}

export async function listDepartments(companyCode: string): Promise<Array<{ id: string; name: string }>> {
  const res = await http.get<APIResponse<Array<{ id: string; name: string }>>>(
    "/auth/departments",
    { params: { company_code: companyCode } }
  );
  return res.data.data;
}
