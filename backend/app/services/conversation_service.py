"""对话业务逻辑层。"""
import logging
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.deps import CurrentUser
from app.core.config import settings
from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.db.conversation import Conversation, Message
from app.rag.generator import (
    generate_answer,
    generate_answer_stream,
    generate_answer_with_tools,
    generate_answer_stream_with_tools,
)
from app.rag.retriever import hybrid_search
from app.services.agent_service import AgentService

logger = logging.getLogger(__name__)


class ConversationService:
    """对话管理服务"""

    def __init__(self, db: AsyncSession, current_user: CurrentUser | None = None):
        self.db = db
        self.user = current_user

    async def create(
        self, title: str | None = None, agent_type: str = "retrieval"
    ) -> Conversation:
        conv = Conversation(
            title=title,
            agent_type=agent_type,
            user_id=self.user.id if self.user and self.user.is_authenticated else None,
        )
        self.db.add(conv)
        await self.db.commit()
        await self.db.refresh(conv)
        logger.info("对话已创建 | id=%s | agent=%s", conv.id, agent_type)
        return conv

    async def list_all(self) -> list[Conversation]:
        stmt = select(Conversation).order_by(Conversation.updated_at.desc())
        if self.user and self.user.is_authenticated and settings.MULTI_TENANT_ENABLED:
            stmt = stmt.where(Conversation.user_id == self.user.id)
        result = await self.db.execute(stmt)
        return list(result.scalars().all())

    async def get_by_id(self, conv_id: UUID) -> Conversation:
        stmt = (
            select(Conversation)
            .options(selectinload(Conversation.messages))
            .where(Conversation.id == conv_id)
        )
        result = await self.db.execute(stmt)
        conv = result.scalar()
        if conv is None:
            raise NotFoundException(message=f"对话不存在: {conv_id}")
        if (
            self.user and self.user.is_authenticated
            and settings.MULTI_TENANT_ENABLED
            and conv.user_id is not None
            and conv.user_id != self.user.id
        ):
            raise ForbiddenException(message="无权访问该对话")
        return conv

    async def delete(self, conv_id: UUID) -> None:
        conv = await self.get_by_id(conv_id)
        await self.db.delete(conv)
        await self.db.commit()
        logger.info("对话已删除 | id=%s", conv_id)

    async def chat(
        self,
        conv_id: UUID,
        query: str,
        kb_ids: list[UUID] | None = None,
        top_k: int = 5,
    ) -> dict:
        """在对话中发送消息，返回 AI 回复"""
        conv = await self.get_by_id(conv_id)

        # 1. 混合检索（含部门隔离）
        dept_id = _get_user_dept(self.user)
        chunks = await hybrid_search(
            self.db,
            query=query,
            kb_ids=kb_ids,
            top_k=top_k * 2,
            department_id=dept_id,
        )
        top_chunks = chunks[:top_k]

        # 2. 构建对话历史
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in conv.messages[-6:]
        ]

        # 3. 查找 Agent 配置
        system_prompt = None
        tool_names: list[str] = []
        agent_svc = AgentService(self.db)
        agent = await agent_svc.get_active_by_type(conv.agent_type, department_id=dept_id)
        if agent:
            if agent.system_prompt:
                system_prompt = agent.system_prompt
            if agent.tools:
                tool_names = _extract_tool_names(agent.tools)

        # 4. 生成回答 (有工具走 Tool Calling，无工具走直接生成)
        tool_calls_history: list[dict] = []
        if tool_names:
            result = await generate_answer_with_tools(
                query=query,
                context_chunks=top_chunks,
                chat_history=history,
                system_prompt=system_prompt,
                tool_names=tool_names,
            )
            answer = result["answer"]
            tool_calls_history = result.get("tool_calls", [])
        else:
            answer = await generate_answer(query, top_chunks, history, system_prompt)

        # 5. 保存用户消息
        user_msg = Message(
            conversation_id=conv_id,
            role="user",
            content=query,
        )
        self.db.add(user_msg)

        # 6. 保存 AI 回复（带引用）
        citations_for_db = _build_citations(top_chunks)
        assistant_msg = Message(
            conversation_id=conv_id,
            role="assistant",
            content=answer,
            citations=citations_for_db,
        )
        self.db.add(assistant_msg)

        # 7. 更新对话标题
        if conv.title is None:
            conv.title = query[:50]

        await self.db.commit()
        await self.db.refresh(assistant_msg)

        return {
            "answer": answer,
            "citations": _build_citation_objects(top_chunks),
            "conversation_id": conv_id,
            "message_id": assistant_msg.id,
            "tool_calls": tool_calls_history if tool_calls_history else None,
        }

    async def chat_stream(
        self,
        conv_id: UUID,
        query: str,
        kb_ids: list[UUID] | None = None,
        top_k: int = 5,
    ):
        """流式对话 — SSE（Server-Sent Events），支持 Tool Calling"""
        import json

        conv = await self.get_by_id(conv_id)

        # 1. 混合检索（含部门隔离）
        dept_id = _get_user_dept(self.user)
        chunks = await hybrid_search(
            self.db,
            query=query,
            kb_ids=kb_ids,
            top_k=top_k * 2,
            department_id=dept_id,
        )
        top_chunks = chunks[:top_k]

        # 2. 构建对话历史
        history = [
            {"role": msg.role, "content": msg.content}
            for msg in conv.messages[-6:]
        ]

        # 3. 查找 Agent 配置
        system_prompt = None
        tool_names: list[str] = []
        agent_svc = AgentService(self.db)
        agent = await agent_svc.get_active_by_type(conv.agent_type, department_id=dept_id)
        if agent:
            if agent.system_prompt:
                system_prompt = agent.system_prompt
            if agent.tools:
                tool_names = _extract_tool_names(agent.tools)

        # 4. 构建引用数据
        citations_for_db = _build_citations(top_chunks)

        # 5. 保存用户消息（在流式开始前 commit，避免长连接导致 DB 事务超时）
        user_msg = Message(
            conversation_id=conv_id,
            role="user",
            content=query,
        )
        self.db.add(user_msg)

        # 6. 更新对话标题
        if conv.title is None:
            conv.title = query[:50]

        # 在流式调用 LLM 之前提交用户消息，减少流后的 DB 操作量
        await self.db.commit()

        # 7. 流式生成
        full_answer = ""
        tool_calls_history: list[dict] = []
        loop_emitted_done = False  # Loop 已 emit done 时跳过重复的 done

        try:
            if tool_names:
                # ── Tool Calling 流式 ──
                async for event in generate_answer_stream_with_tools(
                    query=query,
                    context_chunks=top_chunks,
                    chat_history=history,
                    system_prompt=system_prompt,
                    tool_names=tool_names,
                ):
                    if event.startswith("data: "):
                        yield event
                        try:
                            parsed = json.loads(event[6:].strip())
                            if parsed.get("type") == "chunk":
                                full_answer += parsed.get("content", "")
                            elif parsed.get("type") == "done":
                                full_answer = parsed.get("answer", full_answer)
                                tool_calls_history = parsed.get("tool_calls", [])
                                loop_emitted_done = True
                        except json.JSONDecodeError:
                            pass
                    else:
                        full_answer += event
                        yield f"data: {json.dumps({'type': 'chunk', 'content': event}, ensure_ascii=False)}\n\n"
            else:
                # ── 无工具流式 ──
                async for token in generate_answer_stream(
                    query, top_chunks, history, system_prompt
                ):
                    full_answer += token
                    yield f"data: {json.dumps({'type': 'chunk', 'content': token}, ensure_ascii=False)}\n\n"
        except Exception as stream_err:
            logger.exception("流式生成异常 | conv_id=%s | %s", conv_id, stream_err)
            error_event = {
                "type": "error",
                "message": f"生成回答时出错: {str(stream_err)}",
            }
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"
            return

        # 8. 保存 AI 回复（异常不影响已流式输出的内容）
        message_id = None
        try:
            assistant_msg = Message(
                conversation_id=conv_id,
                role="assistant",
                content=full_answer,
                citations=citations_for_db if not tool_names else None,
            )
            self.db.add(assistant_msg)
            await self.db.commit()
            await self.db.refresh(assistant_msg)
            message_id = str(assistant_msg.id)
        except Exception as db_err:
            logger.exception("保存 AI 回复失败 | conv_id=%s | %s", conv_id, db_err)
            # DB 保存失败不影响已输出的内容，发送错误提示
            error_event = {
                "type": "error",
                "message": "回答已生成但保存失败，请刷新页面后重试",
            }
            yield f"data: {json.dumps(error_event, ensure_ascii=False)}\n\n"
            return

        # 9. 发送结束事件（含引用和工具调用记录）
        if not loop_emitted_done:
            citations = _build_citations(top_chunks)
            done_event = {
                "type": "done",
                "message_id": message_id or "",
                "conversation_id": str(conv_id),
                "citations": citations,
                "tool_calls": tool_calls_history if tool_calls_history else None,
            }
            yield f"data: {json.dumps(done_event, ensure_ascii=False)}\n\n"


# ──────────────── 辅助函数 ────────────────

def _extract_tool_names(tools: list) -> list[str]:
    """从 AgentConfig.tools JSONB 字段提取工具名列表。

    支持两种格式:
      - 纯字符串: ["calculator", "weather_mock"]
      - 带配置的 dict: [{"name": "weather_mock", "config": {...}}]
    """
    names: list[str] = []
    for item in tools:
        if isinstance(item, str):
            names.append(item)
        elif isinstance(item, dict) and "name" in item:
            names.append(item["name"])
    return names


def _build_citations(chunks: list[dict]) -> list[dict]:
    return [
        {
            "document_id": c["document_id"],
            "document_title": c["document_title"],
            "chunk_id": c["chunk_id"],
            "content": c["content"][:200],
            "score": round(c["score"], 4),
        }
        for c in chunks
    ]


def _get_user_dept(user) -> UUID | None:
    """获取用户部门 ID 用于检索过滤。admin 返回 None（不过滤）。"""
    from app.core.permissions import Role
    if user is None or not user.is_authenticated:
        return None
    if user.role == Role.ADMIN.value:
        return None
    return user.department_id if user.department_id else None


def _build_citation_objects(chunks: list[dict]) -> list:
    from app.schemas.knowledge import Citation
    return [
        Citation(
            document_id=c["document_id"],
            document_title=c["document_title"],
            chunk_id=c["chunk_id"],
            content=c["content"][:200],
            score=round(c["score"], 4),
        )
        for c in chunks
    ]
