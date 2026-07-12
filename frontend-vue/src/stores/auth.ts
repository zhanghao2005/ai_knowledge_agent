import { defineStore } from "pinia";
import { ref, computed } from "vue";
import type { User } from "@/api/types";

const STORAGE_PREFIX = "ai_agent_";

export const useAuthStore = defineStore("auth", () => {
  const user = ref<User | null>(null);
  const accessToken = ref("");
  const refreshToken = ref("");

  // 初始化时从 sessionStorage 恢复
  function restore() {
    accessToken.value =
      sessionStorage.getItem(STORAGE_PREFIX + "access_token") || "";
    refreshToken.value =
      sessionStorage.getItem(STORAGE_PREFIX + "refresh_token") || "";
    const u = sessionStorage.getItem(STORAGE_PREFIX + "user");
    if (u) {
      try { user.value = JSON.parse(u); } catch { /* ignore */ }
    }
  }

  function persist() {
    sessionStorage.setItem(
      STORAGE_PREFIX + "access_token",
      accessToken.value
    );
    sessionStorage.setItem(
      STORAGE_PREFIX + "refresh_token",
      refreshToken.value
    );
    if (user.value) {
      sessionStorage.setItem(
        STORAGE_PREFIX + "user",
        JSON.stringify(user.value)
      );
    }
  }

  function setTokens(at: string, rt: string) {
    accessToken.value = at;
    refreshToken.value = rt;
    persist();
  }

  function setUser(u: User) {
    user.value = u;
    persist();
  }

  function logout() {
    user.value = null;
    accessToken.value = "";
    refreshToken.value = "";
    sessionStorage.removeItem(STORAGE_PREFIX + "access_token");
    sessionStorage.removeItem(STORAGE_PREFIX + "refresh_token");
    sessionStorage.removeItem(STORAGE_PREFIX + "user");
    window.location.href = "/login";
  }

  const isLoggedIn = computed(() => !!accessToken.value);
  const isAdmin = computed(() => user.value?.role === "admin");
  const isDeptAdmin = computed(() => user.value?.role === "department_admin");
  const isAdminOrDeptAdmin = computed(() => isAdmin.value || isDeptAdmin.value);

  // 启动时恢复
  restore();

  return {
    user,
    accessToken,
    refreshToken,
    isLoggedIn,
    isAdmin,
    isDeptAdmin,
    isAdminOrDeptAdmin,
    setTokens,
    setUser,
    logout,
    restore,
  };
});
