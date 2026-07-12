"""
混合检索器 — 向量检索 + 关键词检索 → RRF 融合。
"""
import logging
from uuid import UUID

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.rag.embedder import embed_single

logger = logging.getLogger(__name__)


async def hybrid_search(
    db: AsyncSession,
    query: str,
    kb_ids: list[UUID] | None = None,
    top_k: int = 20,
    department_id: UUID | None = None,
) -> list[dict]:
    """
    混合检索：向量语义 + 关键词匹配，RRF 融合排序。

    部门隔离：非 admin 用户只能检索本部门文档 + admin 创建的全局文档（department_id IS NULL）。
    department_id=None 表示 admin/未认证，不做部门过滤。

    返回：[{chunk_id, document_id, document_title, content, score}, ...]
    """
    query_embedding = await embed_single(query)
    logger.info("查询向量化完成 | dims=%d", len(query_embedding))

    vector_results = await _vector_search(db, query_embedding, kb_ids, top_k * 2, department_id)
    logger.info("向量检索结果 | count=%d", len(vector_results))

    keyword_results = await _keyword_search(db, query, kb_ids, top_k * 2, department_id)
    logger.info("关键词检索结果 | count=%d", len(keyword_results))

    merged = _rrf_fusion(vector_results, keyword_results)
    logger.info("RRF 融合后 | count=%d", len(merged))
    return merged[:top_k]


async def _vector_search(
    db: AsyncSession,
    embedding: list[float],
    kb_ids: list[UUID] | None,
    top_k: int,
    department_id: UUID | None = None,
) -> list[dict]:
    """向量相似度检索（余弦相似度）— 含部门隔离"""
    vec_str = "[" + ",".join(str(x) for x in embedding) + "]"

    filters = []
    params: dict = {}
    if kb_ids:
        filters.append("d.kb_id = ANY(:kb_ids)")
        params["kb_ids"] = [str(k) for k in kb_ids]
    if department_id:
        filters.append("(d.department_id = :dept_id OR d.department_id IS NULL)")
        params["dept_id"] = str(department_id)

    dept_filter_sql = "AND " + " AND ".join(filters) if filters else ""

    sql = f"""
        SELECT
            c.id AS chunk_id,
            c.document_id,
            d.title AS document_title,
            c.content,
            1 - (c.embedding <=> '{vec_str}'::vector) AS similarity
        FROM document_chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE c.embedding IS NOT NULL {dept_filter_sql}
        ORDER BY similarity DESC
        LIMIT {int(top_k)}
    """
    result = await db.execute(text(sql), params)
    return [_row_to_dict(row) for row in result]


async def _keyword_search(
    db: AsyncSession,
    query: str,
    kb_ids: list[UUID] | None,
    top_k: int,
    department_id: UUID | None = None,
) -> list[dict]:
    """关键词检索 — 使用 pg_trgm 相似度，支持中文，含部门隔离"""
    filters = []
    if kb_ids:
        filters.append("d.kb_id = ANY(:kb_ids)")
    if department_id:
        filters.append("(d.department_id = :dept_id OR d.department_id IS NULL)")

    dept_filter_sql = "AND " + " AND ".join(filters) if filters else ""

    sql = f"""
        SELECT
            c.id AS chunk_id,
            c.document_id,
            d.title AS document_title,
            c.content,
            similarity(c.content, :query) AS rank
        FROM document_chunks c
        JOIN documents d ON d.id = c.document_id
        WHERE (
            c.content ILIKE '%' || :query || '%'
            OR similarity(c.content, :query) > 0.05
        ) {dept_filter_sql}
        ORDER BY rank DESC
        LIMIT {int(top_k)}
    """

    params = {"query": query}
    if kb_ids:
        params["kb_ids"] = [str(k) for k in kb_ids]
    if department_id:
        params["dept_id"] = str(department_id)

    result = await db.execute(text(sql), params)
    return [_row_to_dict(row) for row in result]


def _rrf_fusion(list_a: list[dict], list_b: list[dict], k: int = 60) -> list[dict]:
    """Reciprocal Rank Fusion"""
    merged: dict[str, dict] = {}

    for rank, item in enumerate(list_a):
        cid = item["chunk_id"]
        item["score"] = 1 / (k + rank + 1)
        merged[cid] = item

    for rank, item in enumerate(list_b):
        cid = item["chunk_id"]
        rrf_score = 1 / (k + rank + 1)
        if cid in merged:
            merged[cid]["score"] += rrf_score
        else:
            item["score"] = rrf_score
            merged[cid] = item

    return sorted(merged.values(), key=lambda x: x["score"], reverse=True)


def _row_to_dict(row) -> dict:
    return {
        "chunk_id": str(row.chunk_id),
        "document_id": str(row.document_id),
        "document_title": row.document_title,
        "content": row.content,
        "score": getattr(row, "similarity", getattr(row, "rank", 0.0)),
    }
