"""
Function Calling Loop — LLM 与 Tool 之间的多轮交互引擎。

核心逻辑:
    1. 将 messages + tools 发送给 LLM
    2. LLM 返回 stop → 结束，返回文本
    3. LLM 返回 tool_calls → 执行工具 → 结果追加到 messages → 回到步骤 1
    4. 达到最大迭代次数 → 强制结束

流式版本:
    收到第一个 delta 后判断:
    - 有 content → 逐 token yield 给前端
    - 有 tool_calls → 暗中累积完整调用 → 执行 → 重新请求
"""
import json
import logging
from typing import AsyncGenerator, Any

from openai import AsyncOpenAI

from app.tools.registry import ToolRegistry
from app.tools.executor import ToolExecutor

logger = logging.getLogger(__name__)

# 最大迭代次数 — 防止死循环
DEFAULT_MAX_ITERATIONS = 5


class FunctionCallingLoop:
    """Function Calling 循环引擎。

    用法:
        loop = FunctionCallingLoop(client, registry, executor, max_iterations=5)

        # 非流式
        result = await loop.run(messages, tools, model="qwen3.7-max")

        # 流式 (SSE)
        async for event in loop.run_stream(messages, tools, model="qwen3.7-max"):
            # event 是 SSE 格式的字符串: "data: {...}\n\n"
            yield event
    """

    def __init__(
        self,
        client: AsyncOpenAI,
        registry: ToolRegistry | None = None,
        executor: ToolExecutor | None = None,
        max_iterations: int = DEFAULT_MAX_ITERATIONS,
    ):
        self.client = client
        self.registry = registry or ToolRegistry.get_instance()
        self.executor = executor or ToolExecutor(self.registry)
        self.max_iterations = max_iterations
        self._call_history: list[dict] = []  # 本次 loop 的工具调用记录

    # ──────────────── 非流式 ────────────────

    async def run(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        model: str = "qwen3.7-max",
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> dict:
        """非流式执行 Function Calling Loop。

        Returns:
            {
                "answer": str,           # LLM 最终回答
                "tool_calls": [          # 本次对话中所有工具调用
                    {"tool_name": "...", "arguments": {...}, "result": ...},
                ],
                "iterations": int,       # 循环次数
            }
        """
        self._call_history = []
        iterations = 0

        while iterations < self.max_iterations:
            iterations += 1
            logger.info(
                "Loop 第 %d/%d 轮 | messages=%d | tools=%d",
                iterations, self.max_iterations, len(messages),
                len(tools) if tools else 0,
            )

            resp = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                tools=tools or None,
                temperature=temperature,
                max_tokens=max_tokens,
            )

            if not resp.choices:
                return {
                    "answer": "",
                    "tool_calls": self._call_history,
                    "iterations": iterations,
                }
            choice = resp.choices[0]
            finish = choice.finish_reason

            if finish == "stop":
                return {
                    "answer": choice.message.content or "",
                    "tool_calls": self._call_history,
                    "iterations": iterations,
                }

            elif finish == "tool_calls":
                # LLM 要求调用工具
                tool_calls = choice.message.tool_calls
                if not tool_calls:
                    return {
                        "answer": choice.message.content or "",
                        "tool_calls": self._call_history,
                        "iterations": iterations,
                    }

                # 1. 将 LLM 的 tool_calls 响应追加到 messages
                messages.append({
                    "role": "assistant",
                    "content": choice.message.content,
                    "tool_calls": [
                        {
                            "id": tc.id,
                            "type": "function",
                            "function": {
                                "name": tc.function.name,
                                "arguments": tc.function.arguments,
                            },
                        }
                        for tc in tool_calls
                    ],
                })

                # 2. 执行工具
                raw_calls = [
                    {
                        "id": tc.id,
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in tool_calls
                ]
                results = await self.executor.execute_batch(raw_calls, parallel=True)

                # 3. 记录调用历史
                for tc, tr in zip(tool_calls, results):
                    try:
                        args = json.loads(tc.function.arguments) if isinstance(tc.function.arguments, str) else tc.function.arguments
                    except json.JSONDecodeError:
                        args = {}
                    self._call_history.append({
                        "tool_name": tc.function.name,
                        "arguments": args,
                        "result": tr.result if tr.success else None,
                        "error": tr.error if not tr.success else None,
                        "duration_ms": tr.duration_ms,
                    })

                # 4. 将工具结果追加到 messages
                for tc, tr in zip(tool_calls, results):
                    messages.append(tr.to_llm_message(tc.id))

                # 5. 继续循环 → LLM 看到工具结果后生成回答
                continue

            else:
                # 其他 finish_reason (length, content_filter 等)
                return {
                    "answer": choice.message.content or "",
                    "tool_calls": self._call_history,
                    "iterations": iterations,
                }

        # 达到最大迭代次数
        logger.warning("达到最大迭代次数 %d，强制结束", self.max_iterations)
        return {
            "answer": "任务执行步骤过多，已终止。请简化您的问题后重试。",
            "tool_calls": self._call_history,
            "iterations": iterations,
        }

    # ──────────────── 流式 ────────────────

    async def run_stream(
        self,
        messages: list[dict],
        tools: list[dict] | None = None,
        model: str = "qwen3.7-max",
        temperature: float = 0.3,
        max_tokens: int = 2000,
    ) -> AsyncGenerator[str, None]:
        """流式执行 Function Calling Loop。

        Yield SSE 格式的字符串:
            data: {"type":"chunk","content":"你好"}
            data: {"type":"tool_call","name":"calculator","arguments":{...}}
            data: {"type":"tool_result","name":"calculator","success":true,...}
            data: {"type":"done","answer":"...","tool_calls":[...]}
        """
        self._call_history = []
        iterations = 0

        while iterations < self.max_iterations:
            iterations += 1
            logger.info(
                "Loop(stream) 第 %d/%d 轮 | messages=%d",
                iterations, self.max_iterations, len(messages),
            )

            stream = await self.client.chat.completions.create(
                model=model,
                messages=messages,
                tools=tools or None,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=True,
            )

            # 收集流式响应，判断是否有 tool_calls
            collected_content: list[str] = []
            collected_tool_calls: dict[int, dict] = {}  # index → {id, name, arguments_parts}
            finish_reason: str | None = None
            has_tool_calls = False

            async for chunk in stream:
                if not chunk.choices:
                    continue
                delta = chunk.choices[0].delta
                finish_reason = chunk.choices[0].finish_reason

                # 处理 tool_calls delta
                if delta.tool_calls:
                    has_tool_calls = True
                    for tc_delta in delta.tool_calls:
                        idx = tc_delta.index
                        if idx not in collected_tool_calls:
                            collected_tool_calls[idx] = {
                                "id": tc_delta.id or "",
                                "name": "",
                                "arguments_parts": [],
                            }
                        entry = collected_tool_calls[idx]
                        if tc_delta.id:
                            entry["id"] = tc_delta.id
                        if tc_delta.function:
                            if tc_delta.function.name:
                                entry["name"] += tc_delta.function.name
                            if tc_delta.function.arguments:
                                entry["arguments_parts"].append(tc_delta.function.arguments)

                # 处理 content delta
                if delta.content:
                    collected_content.append(delta.content)
                    yield _sse({"type": "chunk", "content": delta.content})

            # 流结束 → 判断结果类型
            if has_tool_calls and finish_reason == "tool_calls":
                # 组装完整 tool_calls
                tool_calls_data: list[dict] = []
                for idx in sorted(collected_tool_calls.keys()):
                    entry = collected_tool_calls[idx]
                    args_str = "".join(entry["arguments_parts"])
                    tool_calls_data.append({
                        "id": entry["id"],
                        "function": {
                            "name": entry["name"],
                            "arguments": args_str,
                        },
                    })

                    # yield 工具调用事件给前端
                    try:
                        args_parsed = json.loads(args_str)
                    except json.JSONDecodeError:
                        args_parsed = {"raw": args_str}
                    yield _sse({
                        "type": "tool_call",
                        "name": entry["name"],
                        "arguments": args_parsed,
                    })

                # 1. 将 LLM 的 tool_calls 响应追加到 messages
                messages.append({
                    "role": "assistant",
                    "content": None,
                    "tool_calls": [
                        {
                            "id": tc["id"],
                            "type": "function",
                            "function": {
                                "name": tc["function"]["name"],
                                "arguments": tc["function"]["arguments"],
                            },
                        }
                        for tc in tool_calls_data
                    ],
                })

                # 2. 执行工具
                results = await self.executor.execute_batch(tool_calls_data, parallel=True)

                # 3. 记录历史 + yield 结果
                for tc, tr in zip(tool_calls_data, results):
                    try:
                        args = json.loads(tc["function"]["arguments"]) if isinstance(tc["function"]["arguments"], str) else tc["function"]["arguments"]
                    except json.JSONDecodeError:
                        args = {}
                    self._call_history.append({
                        "tool_name": tc["function"]["name"],
                        "arguments": args,
                        "result": tr.result if tr.success else None,
                        "error": tr.error if not tr.success else None,
                        "duration_ms": tr.duration_ms,
                    })
                    yield _sse(tr.to_sse_event())

                # 4. 工具结果追加到 messages
                for tc, tr in zip(tool_calls_data, results):
                    messages.append(tr.to_llm_message(tc["id"]))

                # 5. 继续循环
                continue

            else:
                # 没有 tool_calls → 对话完成
                full_answer = "".join(collected_content)
                yield _sse({
                    "type": "done",
                    "answer": full_answer,
                    "tool_calls": self._call_history,
                    "iterations": iterations,
                })
                return

        # 达到最大迭代次数
        yield _sse({
            "type": "done",
            "answer": "任务执行步骤过多，已终止。请简化您的问题后重试。",
            "tool_calls": self._call_history,
            "iterations": iterations,
        })


def _sse(data: dict) -> str:
    """将 dict 转为 SSE 行格式。"""
    return f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
