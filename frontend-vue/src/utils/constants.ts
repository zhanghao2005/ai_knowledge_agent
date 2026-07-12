export type Role = "admin" | "department_admin" | "editor" | "viewer";

export interface MenuItem {
  label: string;
  icon: string;
  path: string;
  roles: Role[];
}

export const menuItems: MenuItem[] = [
  { label: "对话", icon: "chat", path: "/chat", roles: ["admin", "department_admin", "editor", "viewer"] },
  {
    label: "知识库",
    icon: "bookshelf",
    path: "/knowledge-bases",
    roles: ["admin", "department_admin", "editor", "viewer"],
  },
  {
    label: "Agent 管理",
    icon: "robot",
    path: "/agents",
    roles: ["admin", "department_admin"],
  },
  {
    label: "用户管理",
    icon: "people",
    path: "/admin/users",
    roles: ["admin", "department_admin"],
  },
  {
    label: "部门管理",
    icon: "organization",
    path: "/admin/departments",
    roles: ["admin"],
  },
];

export function getMenuByRole(role: Role): MenuItem[] {
  return menuItems.filter((m) => m.roles.includes(role));
}

export function hasAccess(role: Role, path: string): boolean {
  return menuItems.some((m) => m.path === path && m.roles.includes(role));
}
