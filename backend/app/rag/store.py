"""
向量存储模块 — pgvector 读写。

将 DocumentChunk（内容 + 向量）批量写入数据库。
"""
import logging
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.db.chunk import DocumentChunk
from app.models.db.document import Document

logger = logging.getLogger(__name__)


async def store_chunks(
    db: AsyncSession,
    document_id: UUID,
    chunks: list[str],
    embeddings: list[list[float]],
    token_counts: list[int],
) -> None:
    """
    将分块 + 向量写入 document_chunks 表。
    同时更新 documents 表的 chunk_count 和 status。
    """
    chunk_objs = []
    for i, (text, emb, tc) in enumerate(zip(chunks, embeddings, token_counts)):
        chunk_objs.append(
            DocumentChunk(
                document_id=document_id,
                chunk_index=i,
                content=text,
                embedding=emb,
                token_count=tc,
            )
        )

    db.add_all(chunk_objs)

    # 更新文档状态
    doc = await db.get(Document, document_id)
    if doc:
        doc.chunk_count = len(chunks)
        doc.token_count = sum(token_counts)
        doc.status = "completed"

    await db.commit()
    logger.info("分块已入库 | doc_id=%s | chunks=%d", document_id, len(chunks))
