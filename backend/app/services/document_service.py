"""文档业务逻辑层。"""
import logging
import shutil
import uuid as uuid_lib
from pathlib import Path
from uuid import UUID

from fastapi import UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.exceptions import ForbiddenException, NotFoundException
from app.core.permissions import Role
from app.models.db.document import Document, KnowledgeBase
from app.rag.pipeline import index_document
from app.services.knowledge_service import KnowledgeBaseService

logger = logging.getLogger(__name__)

STORAGE_ROOT = Path(__file__).parent.parent.parent / "storage" / "documents"


class DocumentService:
    """文档管理服务 — 部门级数据隔离"""

    ALLOWED_EXTENSIONS = {
        ".pdf", ".docx", ".doc", ".txt", ".md",
        ".csv", ".xlsx", ".pptx", ".html", ".htm",
    }

    def __init__(self, db: AsyncSession, current_user: CurrentUser | None = None):
        self.db = db
        self.user = current_user

    @property
    def _is_admin(self) -> bool:
        return self.user is not None and self.user.role == Role.ADMIN.value

    def _filter_by_scope(self, stmt):
        """部门级过滤：同部门可见，admin 全量放行。"""
        if not self.user or not self.user.is_authenticated:
            return stmt
        if not settings.MULTI_TENANT_ENABLED:
            return stmt
        if self._is_admin:
            return stmt
        if self.user.department_id:
            from sqlalchemy import or_
            return stmt.where(or_(
                Document.department_id == self.user.department_id,
                Document.department_id.is_(None),
            ))
        return stmt.where(Document.department_id.is_(None))

    def _generate_storage_path(self, kb_id: UUID, original_filename: str) -> Path:
        dir_path = STORAGE_ROOT / str(kb_id)
        dir_path.mkdir(parents=True, exist_ok=True)
        safe_name = f"{uuid_lib.uuid4().hex}_{original_filename}"
        return dir_path / safe_name

    def _validate_file(self, file: UploadFile) -> str:
        if not file.filename:
            raise ValueError("文件名为空")
        ext = Path(file.filename).suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            raise ValueError(f"不支持的文件类型: {ext}")
        return ext

    async def upload(self, kb_id: UUID, file: UploadFile) -> Document:
        # 确认知识库存在（带所有权校验）
        kb_svc = KnowledgeBaseService(self.db, self.user)
        kb = await kb_svc.get_by_id(kb_id)

        ext = self._validate_file(file)
        title = file.filename or "untitled"

        file_path = self._generate_storage_path(kb_id, title)
        with open(file_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        file_size = file_path.stat().st_size

        doc = Document(
            kb_id=kb_id,
            title=title,
            file_type=ext.lstrip("."),
            file_path=str(file_path.relative_to(STORAGE_ROOT.parent)),
            status="uploaded",
            user_id=self.user.id if self.user and self.user.is_authenticated else None,
            # 系统管理员上传的文档设为全局可见（department_id=NULL），
            # 其他用户上传的文档继承知识库的部门归属
            department_id=None if self._is_admin else kb.department_id,
        )
        self.db.add(doc)
        await self.db.commit()
        await self.db.refresh(doc)

        logger.info(
            "文档上传成功 | id=%s | title=%s | size=%d | kb=%s | dept=%s",
            doc.id, title, file_size, kb_id, doc.department_id,
        )

        import asyncio
        asyncio.create_task(index_document(doc.id))

        return doc

    async def list_all(self, kb_id: UUID | None = None) -> list[Document]:
        stmt = select(Document).order_by(Document.created_at.desc())
        if kb_id:
            stmt = stmt.where(Document.kb_id == kb_id)
        stmt = self._filter_by_scope(stmt)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, doc_id: UUID) -> Document:
        doc = await self.db.get(Document, doc_id)
        if doc is None:
            raise NotFoundException(message=f"文档不存在: {doc_id}")
        self._check_ownership(doc)
        return doc

    async def delete(self, doc_id: UUID) -> None:
        doc = await self.get_by_id(doc_id)

        if doc.file_path:
            abs_path = STORAGE_ROOT.parent / doc.file_path
            if abs_path.exists():
                abs_path.unlink()

        # 先显式删除所有 chunks，确保不会被检索到
        from sqlalchemy import delete as sa_delete
        from app.models.db.chunk import DocumentChunk
        await self.db.execute(
            sa_delete(DocumentChunk).where(DocumentChunk.document_id == doc_id)
        )

        await self.db.delete(doc)
        await self.db.commit()
        logger.info("文档已删除 | id=%s | title=%s", doc_id, doc.title)

    def _check_ownership(self, obj) -> None:
        if not self.user or not self.user.is_authenticated:
            return
        if not settings.MULTI_TENANT_ENABLED:
            return
        if self._is_admin:
            return
        # 全局文档（admin 创建的）— 所有用户可见
        if obj.department_id is None:
            return
        # 部门级校验
        if self.user.department_id and obj.department_id is not None:
            if obj.department_id != self.user.department_id:
                raise ForbiddenException(message="无权访问其他部门的文档")
            return
        if obj.user_id is not None and obj.user_id != self.user.id:
            raise ForbiddenException(message="无权访问该资源")
