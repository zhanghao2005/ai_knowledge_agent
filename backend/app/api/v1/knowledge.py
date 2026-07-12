"""知识检索 API。"""
from uuid import UUID

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import CurrentUser, get_current_user, get_db
from app.core.config import settings
from app.core.permissions import Role
from app.rag.generator import generate_answer
from app.rag.retriever import hybrid_search
from app.schemas.knowledge import Citation, QueryRequest, QueryResponse
from app.schemas.response import APIResponse

router = APIRouter(prefix="/knowledge")


def _get_user_dept(user) -> UUID | None:
    """获取用户部门 ID 用于检索过滤。admin 返回 None（不过滤）。"""
    if user is None or not user.is_authenticated:
        return None
    if user.role == Role.ADMIN.value:
        return None
    return user.department_id if user.department_id else None


@router.post("/query", response_model=APIResponse[QueryResponse])
async def query_knowledge(
    data: QueryRequest,
    db: AsyncSession = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    dept_id = _get_user_dept(current_user)
    chunks = await hybrid_search(
        db,
        query=data.query,
        kb_ids=data.kb_ids,
        top_k=data.top_k * 2,
        department_id=dept_id,
    )

    top_chunks = chunks[: data.top_k]

    history = None
    if data.history:
        history = [{"role": h.role, "content": h.content} for h in data.history]
    answer = await generate_answer(data.query, top_chunks, history)

    citations = [
        Citation(
            document_id=c["document_id"],
            document_title=c["document_title"],
            chunk_id=c["chunk_id"],
            content=c["content"][:200],
            score=round(c["score"], 4),
        )
        for c in top_chunks
    ]

    citation_parts = []
    for i, c in enumerate(citations, 1):
        preview = c.content[:100].replace("\n", " ")
        citation_parts.append(
            f"{i}. **{c.document_title}** (相关度: {c.score:.2f})\n   > {preview}..."
        )
    citation_text = "\n\n".join(citation_parts) if citation_parts else ""

    return APIResponse.success(
        data=QueryResponse(
            answer=answer,
            citations=citations,
            citation_text=citation_text,
            tokens_used=0,
        )
    )
