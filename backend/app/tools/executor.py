"""
工具执行器 — 接收 LLM 的 tool_calls，校验参数，执行工具，收集结果。

职责:
1. 解析 LLM 返回的 tool_calls (JSON 字符串 → dict)
2. 从 ToolRegistry 查找对应工具
3. 调用 tool.safe_execute() (含异常保护 + 耗时统计)
4. 支持并行执行多个无依赖的 tool_calls
5. 记录每次调用的完整日志
"""
import asyncio
import json
import logging
from typing import Any

from app.tools.registry import ToolRegistry
from app.tools.base import ToolResult

logger = logging.getLogger(__name__)


class ToolExecutor:
    """工具执行器。

    用法:
        registry = ToolRegistry.get_instance()
        executor = ToolExecutor(registry)

        # 单个执行
        result = await executor.execute("calculator", {"expression": "2+3"})

        # 批量执行 (LLM 返回的原始 tool_calls)
        results = await executor.execute_batch([
            {"id": "call_1", "function": {"name": "calculator", "arguments": '{"expression":"1+2"}'}},
            {"id": "call_2", "function": {"name": "weather_mock", "arguments": '{"city":"北京"}'}},
        ])
    """

    def __init__(self, registry: ToolRegistry | None = None):
        self.registry = registry or ToolRegistry.get_instance()

    # ──────────────── 单个工具执行 ────────────────

    async def execute(self, name: str, arguments: dict[str, Any]) -> ToolResult:
        """执行单个工具。

        Args:
            name: 工具名称 (如 "calculator")
            arguments: 已解析的参数 dict (如 {"expression": "2+3"})

        Returns:
            ToolResult: 统一执行结果
        """
        tool = self.registry.get(name)
        if tool is None:
            logger.warning("工具未注册: %s，可用: %s", name, self.registry.list_names())
            return ToolResult(
                tool_name=name,
                success=False,
                error=f"工具 '{name}' 未注册。可用工具: {', '.join(self.registry.list_names())}",
            )

        logger.info("执行工具 | name=%s | args=%s", name, json.dumps(arguments, ensure_ascii=False))
        result = await tool.safe_execute(**arguments)
        return result

    # ──────────────── 批量执行 ────────────────

    async def execute_batch(
        self,
        tool_calls: list[dict],
        parallel: bool = True,
    ) -> list[ToolResult]:
        """批量执行工具调用。

        Args:
            tool_calls: OpenAI 格式的 tool_calls 列表:
                [{"id": "call_xxx", "function": {"name": "...", "arguments": "{...}"}}]
            parallel: True 时并行执行所有工具，False 时顺序执行

        Returns:
            ToolResult 列表，与 tool_calls 顺序一一对应
        """
        if not tool_calls:
            return []

        # 先解析参数，JSON 解析失败的直接生成错误 ToolResult
        parse_results: list[tuple[int, dict | None, ToolResult | None]] = []
        # (原始索引, parsed_call_dict, 错误ToolResult)

        for i, tc in enumerate(tool_calls):
            func = tc.get("function", {})
            name = func.get("name", "unknown")
            raw_args = func.get("arguments", "{}")

            try:
                arguments = json.loads(raw_args) if isinstance(raw_args, str) else raw_args
                parse_results.append((i, {"name": name, "arguments": arguments}, None))
            except json.JSONDecodeError:
                logger.warning("工具参数 JSON 解析失败 | tool=%s | args=%s", name, raw_args)
                error_result = ToolResult(
                    tool_name=name,
                    success=False,
                    error=f"参数 JSON 解析失败: {raw_args[:100]}",
                )
                parse_results.append((i, None, error_result))

        if parallel:
            # 并行执行所有解析成功的工具
            coros = []
            for _, parsed, error in parse_results:
                if error is None:
                    coros.append(self.execute(parsed["name"], parsed["arguments"]))
                else:
                    coros.append(None)  # 占位，后面跳过

            gathered = []
            for c in coros:
                if c is not None:
                    gathered.append(c)
            raw_results = await asyncio.gather(*gathered, return_exceptions=True) if gathered else []

            # 按原始顺序重建结果
            final: list[ToolResult] = []
            gather_idx = 0
            for _, parsed, error in parse_results:
                if error is not None:
                    final.append(error)
                else:
                    r = raw_results[gather_idx]
                    gather_idx += 1
                    if isinstance(r, ToolResult):
                        final.append(r)
                    else:
                        final.append(ToolResult(
                            tool_name=parsed["name"],
                            success=False,
                            error=f"执行器异常: {type(r).__name__}: {r}",
                        ))
            return final
        else:
            final: list[ToolResult] = []
            for _, parsed, error in parse_results:
                if error is not None:
                    final.append(error)
                else:
                    result = await self.execute(parsed["name"], parsed["arguments"])
                    final.append(result)
            return final

    # ──────────────── 统计 ────────────────

    def get_stats(self) -> dict:
        """获取执行器统计信息。"""
        return {
            "registered_tools": len(self.registry),
            "available_tools": self.registry.list_names(),
        }
