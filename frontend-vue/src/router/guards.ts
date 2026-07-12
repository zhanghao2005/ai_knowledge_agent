import type { Router } from "vue-router";
import { useAuthStore } from "@/stores/auth";

export function setupGuards(router: Router) {
  router.beforeEach(async (to) => {
    const auth = useAuthStore();

    // 登录页：已登录则跳首页
    if (to.meta.guest) {
      if (auth.isLoggedIn) return "/chat";
      return true;
    }

    // 未登录 → 跳登录
    if (!auth.isLoggedIn) return "/login";

    // 角色权限校验
    const roles = to.meta.roles as string[] | undefined;
    if (roles && roles.length > 0) {
      const userRole = auth.user?.role || "editor";
      if (!roles.includes(userRole)) return "/403";
    }

    return true;
  });
}
