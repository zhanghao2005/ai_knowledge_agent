"""知识库业务逻辑层。"""
import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.exceptions import ForbiddenException, NotFoundException
from app.core.permissions import Role
from app.models.db.document import KnowledgeBase
from app.schemas.knowledge import KnowledgeBaseCreate, KnowledgeBaseUpdate

logger = logging.getLogger(__name__)


class KnowledgeBaseService:
    """知识库 CRUD 服务 — 部门级数据隔离"""

    def __init__(self, db: AsyncSession, current_user: CurrentUser | None = None):
        self.db = db
        self.user = current_user

    @property
    def _is_admin(self) -> bool:
        return self.user is not None and self.user.role == Role.ADMIN.value

    def _filter_by_scope(self, stmt):
        """部门级过滤：同部门 + admin 全局知识库可见，admin 全量放行。"""
        if not self.user or not self.user.is_authenticated:
            return stmt
        if not settings.MULTI_TENANT_ENABLED:
            return stmt
        if self._is_admin:
            return stmt
        if self.user.department_id:
            # 本部门 + admin 创建的全局知识库（department_id IS NULL）
            from sqlalchemy import or_
            return stmt.where(or_(
                KnowledgeBase.department_id == self.user.department_id,
                KnowledgeBase.department_id.is_(None),
            ))
        # 无部门的用户只能看到全局知识库
        return stmt.where(KnowledgeBase.department_id.is_(None))

    async def create(self, data: KnowledgeBaseCreate) -> KnowledgeBase:
        kb = KnowledgeBase(
            name=data.name,
            description=data.description,
            embedding_model=data.embedding_model,
            chunk_size=data.chunk_size,
            chunk_overlap=data.chunk_overlap,
            user_id=self.user.id if self.user and self.user.is_authenticated else None,
            department_id=None if self._is_admin else (self.user.department_id if self.user and self.user.is_authenticated else None),
        )
        self.db.add(kb)
        await self.db.commit()
        await self.db.refresh(kb)
        logger.info("知识库已创建 | id=%s | name=%s | dept=%s", kb.id, kb.name, kb.department_id)
        return kb

    async def list_all(self) -> list[KnowledgeBase]:
        stmt = select(KnowledgeBase).order_by(KnowledgeBase.created_at.desc())
        stmt = self._filter_by_scope(stmt)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, kb_id: UUID) -> KnowledgeBase:
        kb = await self.db.get(KnowledgeBase, kb_id)
        if kb is None:
            raise NotFoundException(message=f"知识库不存在: {kb_id}")
        self._check_ownership(kb)
        return kb

    async def update(self, kb_id: UUID, data: KnowledgeBaseUpdate) -> KnowledgeBase:
        kb = await self.get_by_id(kb_id)
        update_data = data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(kb, field, value)
        await self.db.commit()
        await self.db.refresh(kb)
        logger.info("知识库已更新 | id=%s", kb_id)
        return kb

    async def delete(self, kb_id: UUID) -> None:
        kb = await self.get_by_id(kb_id)

        # 显式级联删除：chunks → documents → KB，不依赖 ORM cascade
        from sqlalchemy import delete as sa_delete
        from app.models.db.chunk import DocumentChunk
        from app.models.db.document import Document

        doc_ids = await self.db.execute(
            select(Document.id).where(Document.kb_id == kb_id)
        )
        doc_id_list = [row[0] for row in doc_ids]
        if doc_id_list:
            await self.db.execute(
                sa_delete(DocumentChunk).where(
                    DocumentChunk.document_id.in_(doc_id_list)
                )
            )
            await self.db.execute(
                sa_delete(Document).where(Document.kb_id == kb_id)
            )
            await self.db.flush()

        await self.db.delete(kb)
        await self.db.commit()
        logger.info("知识库已删除 | id=%s | name=%s | 附带删除文档%d个", kb_id, kb.name, len(doc_id_list))

    def _check_ownership(self, obj) -> None:
        if not self.user or not self.user.is_authenticated:
            return
        if not settings.MULTI_TENANT_ENABLED:
            return
        if self._is_admin:
            return
        # 全局知识库（admin 创建的）— 所有用户可见
        if obj.department_id is None:
            return
        # 部门级校验
        if self.user.department_id and obj.department_id is not None:
            if obj.department_id != self.user.department_id:
                raise ForbiddenException(message="无权访问其他部门的知识库")
            return
        # 无部门的用户回退到个人级校验
        if obj.user_id is not None and obj.user_id != self.user.id:
            raise ForbiddenException(message="无权访问该资源")
