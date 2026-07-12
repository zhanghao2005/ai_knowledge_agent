"""
RAG Pipeline 入口 — 编排文档索引全流程。

流程：加载 → 分割 → 向量化 → 存储
"""
import logging
from pathlib import Path
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import async_session
from app.models.db.document import Document
from app.rag.embedder import embed_texts
from app.rag.loader import load_document
from app.rag.splitter import count_tokens, split_text
from app.rag.store import store_chunks

logger = logging.getLogger(__name__)

STORAGE_ROOT = Path(__file__).parent.parent.parent / "storage"


async def index_document(document_id: UUID) -> None:
    """
    索引单个文档（独立会话，适合后台任务调用）。
    """
    async with async_session() as db:
        doc = await db.get(Document, document_id)
        if doc is None:
            logger.error("文档不存在 | id=%s", document_id)
            return

        doc.status = "processing"
        await db.commit()

        try:
            file_path = STORAGE_ROOT / doc.file_path if doc.file_path else None
            if not file_path or not file_path.exists():
                raise FileNotFoundError(f"文件不存在: {file_path}")
            text = load_document(str(file_path), doc.file_type)
            logger.info("文档加载完成 | id=%s | chars=%d", document_id, len(text))

            chunks = split_text(text)
            logger.info("文档分割完成 | id=%s | chunks=%d", document_id, len(chunks))

            embeddings = await embed_texts(chunks)

            # 再次检查文档是否仍存在（防止索引期间文档被删除的竞态条件）
            doc = await db.get(Document, document_id)
            if doc is None:
                logger.warning("文档在索引过程中被删除，跳过存储 | id=%s", document_id)
                return

            token_counts = [count_tokens(c) for c in chunks]
            await store_chunks(db, document_id, chunks, embeddings, token_counts)

            logger.info("文档索引完成 | id=%s | title=%s", document_id, doc.title)

        except Exception as e:
            logger.exception("文档索引失败 | id=%s | %s", document_id, e)
            doc.status = "failed"
            await db.commit()
