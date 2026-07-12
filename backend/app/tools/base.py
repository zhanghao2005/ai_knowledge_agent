"""
工具抽象基类 + 执行结果封装。

设计原则:
- ToolBase: 所有工具的抽象父类，定义统一的接口契约
- ToolResult: 统一的执行结果，屏蔽具体工具的差异
- 高层模块 (Executor/Loop) 只依赖这两个抽象，不依赖具体工具
"""
import time
import logging
from abc import ABC, abstractmethod
from typing import Any, ClassVar

logger = logging.getLogger(__name__)


class ToolResult:
    """工具执行结果 — 成功/失败统一封装。

    LLM 需要标准格式的工具结果才能接入对话上下文，
    Executor 需要统一的成功/失败信息来记日志，
    前端需要通过 SSE 收到结构化的工具状态。
    """

    def __init__(
        self,
        tool_name: str,
        success: bool,
        result: Any = None,
        error: str | None = None,
        duration_ms: float = 0.0,
    ):
        self.tool_name = tool_name
        self.success = success
        self.result = result
        self.error = error
        self.duration_ms = duration_ms

    def to_llm_message(self, tool_call_id: str = "") -> dict:
        """转为 OpenAI tool role 消息格式。

        这是 LLM 能理解的工具结果格式:
        {"role": "tool", "tool_call_id": "call_xxx", "content": "..."}
        """
        content = str(self.result) if self.success else f"工具执行失败: {self.error}"
        return {
            "role": "tool",
            "tool_call_id": tool_call_id,
            "content": content,
        }

    def to_sse_event(self) -> dict:
        """转为 SSE 事件，前端可直接展示工具调用状态。"""
        return {
            "type": "tool_result",
            "tool_name": self.tool_name,
            "success": self.success,
            "result": self.result,
            "error": self.error,
            "duration_ms": self.duration_ms,
        }

    def __repr__(self) -> str:
        status = "✓" if self.success else "✗"
        return f"ToolResult({self.tool_name} {status} {self.duration_ms:.1f}ms)"


class ToolBase(ABC):
    """工具抽象基类。

    每个工具必须:
    1. 定义 name / description / parameters (OpenAI function calling 格式)
    2. 实现 async execute(**kwargs) → ToolResult

    子类只需要关注自己的业务逻辑，
    to_openai_function() 统一生成 OpenAI function definition。
    """

    # ── 子类必须定义 ──
    name: str
    description: str
    parameters: dict  # JSON Schema 格式的参数定义

    # ── 可选覆盖 ──
    timeout: float = 30.0  # 执行超时 (秒)
    permission_level: ClassVar[str] = "public"  # public | internal | restricted

    @abstractmethod
    async def execute(self, **kwargs) -> ToolResult:
        """执行工具 — 子类必须实现。"""
        ...

    def to_openai_function(self) -> dict:
        """生成 OpenAI function calling 格式的工具定义。

        返回值可直接传入 chat.completions.create(tools=[...])。

        OpenAI 格式:
        {
            "type": "function",
            "function": {
                "name": "calculator",
                "description": "执行数学计算",
                "parameters": {
                    "type": "object",
                    "properties": {...},
                    "required": [...]
                }
            }
        }
        """
        return {
            "type": "function",
            "function": {
                "name": self.name,
                "description": self.description,
                "parameters": self.parameters,
            },
        }

    async def safe_execute(self, **kwargs) -> ToolResult:
        """带异常保护 + 耗时统计的执行包装。

        Executor 调用这个而不是直接 execute()，
        确保任何工具的未捕获异常都被转成 ToolResult(error=...)，
        不会让整个 Function Calling Loop 崩溃。
        """
        start = time.perf_counter()
        try:
            result = await self.execute(**kwargs)
            result.duration_ms = (time.perf_counter() - start) * 1000
            logger.info(
                "工具执行成功 | tool=%s | %.1fms | result=%s",
                self.name,
                result.duration_ms,
                str(result.result)[:100],
            )
            return result
        except Exception as exc:
            duration_ms = (time.perf_counter() - start) * 1000
            logger.exception(
                "工具执行异常 | tool=%s | %.1fms | %s",
                self.name,
                duration_ms,
                exc,
            )
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"{type(exc).__name__}: {exc}",
                duration_ms=duration_ms,
            )
