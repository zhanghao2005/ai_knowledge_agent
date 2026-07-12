import axios, { type AxiosResponse } from "axios";
import { useAuthStore } from "@/stores/auth";
import type { APIResponse } from "./types";

const http = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
  headers: { "Content-Type": "application/json" },
});

// 请求拦截 — 附加 JWT
http.interceptors.request.use((config) => {
  const auth = useAuthStore();
  if (auth.accessToken) {
    config.headers.Authorization = `Bearer ${auth.accessToken}`;
  }
  return config;
});

// 防止并发刷新
let isRefreshing = false;
let refreshQueue: Array<{
  resolve: (token: string) => void;
  reject: (err: Error) => void;
}> = [];

// 响应拦截 — 401 自动刷新
http.interceptors.response.use(
  (res: AxiosResponse<APIResponse>) => {
    const body = res.data;
    if (body.code !== 0) {
      return Promise.reject(new Error(body.message || "请求失败"));
    }
    return res;
  },
  async (error) => {
    const { response, config } = error;
    if (response?.status === 401 && config && !config._retry) {
      const auth = useAuthStore();
      if (!auth.refreshToken) {
        auth.logout();
        return Promise.reject(error);
      }

      if (!isRefreshing) {
        isRefreshing = true;
        try {
          const res = await axios.post("/api/v1/auth/refresh", {
            refresh_token: auth.refreshToken,
          });
          const data = res.data as APIResponse<{ access_token: string; refresh_token: string }>;
          if (data.code === 0) {
            auth.setTokens(data.data.access_token, data.data.refresh_token);
            refreshQueue.forEach((q) => q.resolve(data.data.access_token));
            refreshQueue = [];
            config.headers.Authorization = `Bearer ${data.data.access_token}`;
            config._retry = true;
            return http(config);
          }
        } catch {
          refreshQueue.forEach((q) => q.reject(new Error("Token 刷新失败")));
          refreshQueue = [];
          auth.logout();
        } finally {
          isRefreshing = false;
        }
      } else {
        return new Promise((resolve, reject) => {
          refreshQueue.push({
            resolve: (token: string) => {
              config.headers.Authorization = `Bearer ${token}`;
              config._retry = true;
              resolve(http(config));
            },
            reject,
          });
        });
      }
    }
    return Promise.reject(error);
  }
);

export default http;
