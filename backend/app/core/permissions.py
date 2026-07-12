"""RBAC 角色/权限定义。"""
from enum import Enum


class Role(str, Enum):
    ADMIN = "admin"
    DEPARTMENT_ADMIN = "department_admin"
    EDITOR = "editor"
    VIEWER = "viewer"


class Permission(str, Enum):
    """细粒度权限枚举。"""
    # 知识库
    KB_CREATE = "kb:create"
    KB_UPDATE = "kb:update"
    KB_DELETE = "kb:delete"
    KB_VIEW = "kb:view"
    # 文档
    DOC_UPLOAD = "doc:upload"
    DOC_DELETE = "doc:delete"
    DOC_VIEW = "doc:view"
    # 对话
    CONV_CREATE = "conv:create"
    CONV_DELETE = "conv:delete"
    CONV_VIEW = "conv:view"
    CONV_CHAT = "conv:chat"
    # Agent
    AGENT_CREATE = "agent:create"
    AGENT_UPDATE = "agent:update"
    AGENT_DELETE = "agent:delete"
    AGENT_VIEW = "agent:view"
    # 管理
    USER_MANAGE = "user:manage"
    COMPANY_MANAGE = "company:manage"


ROLE_PERMISSIONS: dict[Role, set[Permission]] = {
    Role.ADMIN: set(Permission),
    Role.DEPARTMENT_ADMIN: {
        Permission.KB_CREATE, Permission.KB_UPDATE, Permission.KB_DELETE, Permission.KB_VIEW,
        Permission.DOC_UPLOAD, Permission.DOC_DELETE, Permission.DOC_VIEW,
        Permission.CONV_CREATE, Permission.CONV_DELETE, Permission.CONV_VIEW, Permission.CONV_CHAT,
        Permission.AGENT_CREATE, Permission.AGENT_UPDATE, Permission.AGENT_DELETE, Permission.AGENT_VIEW,
        Permission.USER_MANAGE,
    },
    Role.EDITOR: {
        Permission.KB_CREATE, Permission.KB_UPDATE, Permission.KB_DELETE, Permission.KB_VIEW,
        Permission.DOC_UPLOAD, Permission.DOC_DELETE, Permission.DOC_VIEW,
        Permission.CONV_CREATE, Permission.CONV_DELETE, Permission.CONV_VIEW, Permission.CONV_CHAT,
        Permission.AGENT_CREATE, Permission.AGENT_UPDATE, Permission.AGENT_DELETE, Permission.AGENT_VIEW,
    },
    Role.VIEWER: {
        Permission.KB_VIEW,
        Permission.DOC_VIEW,
        Permission.CONV_CREATE, Permission.CONV_VIEW, Permission.CONV_CHAT,
        Permission.AGENT_VIEW,
    },
}


def has_permission(role: str, permission: Permission) -> bool:
    """检查角色是否拥有某项权限。"""
    try:
        role_enum = Role(role)
    except ValueError:
        return False
    return permission in ROLE_PERMISSIONS.get(role_enum, set())
