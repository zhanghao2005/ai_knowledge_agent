"""
答案生成器 — 基于检索到的文档片段，用 LLM 生成带引用的回答。

支持:
- 直接生成 (无工具)
- Tool Calling 模式 (LLM 可调用工具)
"""
import logging

from openai import AsyncOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.DASHSCOPE_API_KEY,
            base_url=settings.DASHSCOPE_BASE_URL,
        )
    return _client


SYSTEM_PROMPT = """你是小浩公司知识库助手。根据提供的文档片段回答用户问题。

要求：
1. 只基于提供的文档片段回答，不要编造信息
2. 如果文档不足以回答问题，诚实告知
3. 使用 Markdown 结构化输出：
   - 表格数据（如参数配置、对比信息、人员列表）使用 | 列1 | 列2 | 格式的表格
   - 每个独立模块使用 ## 标题分隔
   - 步骤指引使用有序列表（1. 2. 3.）
   - 要点使用无序列表（- ）
   - 关键信息（姓名、金额、时间、状态）使用 **加粗** 标记
   - 技术栈、标签、分类使用 `行内代码` 标记
4. 回答末尾列出引用的文档名称
5. 回答简洁、专业"""


def _build_messages(
    query: str,
    context_chunks: list[dict],
    chat_history: list[dict] | None = None,
    system_prompt: str | None = None,
) -> list[dict]:
    """构建发送给 LLM 的 messages 列表。"""
    context_parts = []
    for i, chunk in enumerate(context_chunks):
        context_parts.append(
            f"[文档{i+1}: {chunk['document_title']}]\n{chunk['content']}"
        )
    context_text = "\n\n---\n\n".join(context_parts)

    messages = [{"role": "system", "content": system_prompt or SYSTEM_PROMPT}]

    if chat_history:
        messages.extend(chat_history[-6:])

    messages.append({
        "role": "user",
        "content": f"参考文档：\n\n{context_text}\n\n用户问题：{query}",
    })
    return messages


# ──────────────── 无工具生成 (原有逻辑) ────────────────


async def generate_answer(
    query: str,
    context_chunks: list[dict],
    chat_history: list[dict] | None = None,
    system_prompt: str | None = None,
) -> str:
    """基于检索上下文生成回答（无工具调用）。"""
    messages = _build_messages(query, context_chunks, chat_history, system_prompt)
    client = _get_client()
    logger.info("开始生成回答 | model=%s | chunks=%d", settings.LLM_MODEL, len(context_chunks))

    resp = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=2000,
    )

    if not resp.choices:
        return ""
    answer = resp.choices[0].message.content or ""
    logger.info("回答生成完成 | tokens=%s", resp.usage.total_tokens if resp.usage else "?")
    return answer


async def generate_answer_stream(
    query: str,
    context_chunks: list[dict],
    chat_history: list[dict] | None = None,
    system_prompt: str | None = None,
):
    """流式版本（无工具调用）— 异步生成器，逐 token yield 文本。"""
    messages = _build_messages(query, context_chunks, chat_history, system_prompt)
    client = _get_client()
    logger.info("开始流式生成 | model=%s | chunks=%d", settings.LLM_MODEL, len(context_chunks))

    stream = await client.chat.completions.create(
        model=settings.LLM_MODEL,
        messages=messages,
        temperature=0.3,
        max_tokens=2000,
        stream=True,
    )

    async for chunk in stream:
        if not chunk.choices:
            continue
        delta = chunk.choices[0].delta
        if delta.content:
            yield delta.content


# ──────────────── Tool Calling 生成 ────────────────


async def generate_answer_with_tools(
    query: str,
    context_chunks: list[dict],
    chat_history: list[dict] | None = None,
    system_prompt: str | None = None,
    tool_names: list[str] | None = None,
) -> dict:
    """基于检索上下文 + Tool Calling 生成回答。

    Returns:
        {"answer": str, "tool_calls": list[dict]}
    """
    from app.tools import ToolRegistry
    from app.tool_calling import FunctionCallingLoop

    messages = _build_messages(query, context_chunks, chat_history, system_prompt)
    registry = ToolRegistry.get_instance()
    tools = registry.get_functions(tool_names) if tool_names else None

    loop = FunctionCallingLoop(
        client=_get_client(),
        registry=registry,
        max_iterations=settings.TOOL_CALLING_MAX_ITERATIONS,
    )

    if not context_chunks and not tools and not system_prompt:
        return {"answer": "未找到相关文档来回答您的问题。", "tool_calls": []}

    logger.info("Tool Calling 生成 | tools=%s | chunks=%d",
                tool_names, len(context_chunks))

    result = await loop.run(
        messages=messages,
        tools=tools,
        model=settings.LLM_MODEL,
    )
    return result


async def generate_answer_stream_with_tools(
    query: str,
    context_chunks: list[dict],
    chat_history: list[dict] | None = None,
    system_prompt: str | None = None,
    tool_names: list[str] | None = None,
):
    """流式版本 + Tool Calling — SSE 事件生成器。

    Yield 字符串:
        - 纯 token (当 LLM 直接输出文本时)
        - SSE JSON 事件 (tool_call / tool_result / done)
    """
    from app.tools import ToolRegistry
    from app.tool_calling import FunctionCallingLoop

    messages = _build_messages(query, context_chunks, chat_history, system_prompt)
    registry = ToolRegistry.get_instance()
    tools = registry.get_functions(tool_names) if tool_names else None

    loop = FunctionCallingLoop(
        client=_get_client(),
        registry=registry,
        max_iterations=settings.TOOL_CALLING_MAX_ITERATIONS,
    )

    if not context_chunks and not tools and not system_prompt:
        yield "未找到相关文档来回答您的问题。"
        return

    logger.info("Tool Calling 流式生成 | tools=%s | chunks=%d",
                tool_names, len(context_chunks))

    async for event in loop.run_stream(
        messages=messages,
        tools=tools,
        model=settings.LLM_MODEL,
    ):
        yield event
