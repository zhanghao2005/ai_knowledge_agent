"""
API v1 路由聚合。

所有 v1 子路由在这里统一注册，前缀 /api/v1。
新增模块时：新建一个文件 → 在这里 import 并 router.include_router()
"""
from fastapi import APIRouter

from app.api.v1 import (
    admin,
    agents,
    auth,
    conversations,
    documents,
    knowledge,
    knowledge_bases,
)

router = APIRouter(prefix="/api/v1")

router.include_router(auth.router, tags=["认证"])
router.include_router(admin.router, tags=["系统管理"])
router.include_router(knowledge_bases.router, tags=["知识库管理"])
router.include_router(documents.router, tags=["文档管理"])
router.include_router(knowledge.router, tags=["知识检索"])
router.include_router(conversations.router, tags=["对话管理"])
router.include_router(agents.router, tags=["Agent 管理"])
