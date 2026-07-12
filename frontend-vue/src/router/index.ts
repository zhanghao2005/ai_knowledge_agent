import { createRouter, createWebHistory } from "vue-router";
import { setupGuards } from "./guards";

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: "/login",
      name: "Login",
      component: () => import("@/views/login/LoginView.vue"),
      meta: { guest: true },
    },
    {
      path: "/",
      redirect: "/chat",
    },
    {
      path: "/chat",
      name: "Chat",
      component: () => import("@/views/chat/ChatView.vue"),
    },
    {
      path: "/chat/:conversationId",
      name: "ChatDetail",
      component: () => import("@/views/chat/ChatView.vue"),
    },
    {
      path: "/knowledge-bases",
      name: "KnowledgeBases",
      component: () => import("@/views/knowledge/KnowledgeBaseList.vue"),
    },
    {
      path: "/agents",
      name: "Agents",
      component: () => import("@/views/agents/AgentList.vue"),
      meta: { roles: ["admin", "department_admin"] },
    },
    {
      path: "/admin/users",
      name: "AdminUsers",
      component: () => import("@/views/admin/UserList.vue"),
      meta: { roles: ["admin", "department_admin"] },
    },
    {
      path: "/admin/departments",
      name: "AdminDepartments",
      component: () => import("@/views/admin/DepartmentList.vue"),
      meta: { roles: ["admin"] },
    },
    {
      path: "/403",
      name: "Forbidden",
      component: () => import("@/views/error/ForbiddenView.vue"),
    },
    {
      path: "/:pathMatch(.*)*",
      name: "NotFound",
      component: () => import("@/views/error/NotFoundView.vue"),
    },
  ],
});

setupGuards(router);

export default router;
