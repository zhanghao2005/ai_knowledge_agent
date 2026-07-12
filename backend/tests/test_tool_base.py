"""测试 ToolBase + ToolResult — 无需数据库，纯单元测试。"""
import pytest

from app.tools.base import ToolBase, ToolResult


# ── 测试用 Mock 工具 ──

class MockAddTool(ToolBase):
    name = "mock_add"
    description = "两数相加"
    parameters = {
        "type": "object",
        "properties": {
            "a": {"type": "number", "description": "第一个数"},
            "b": {"type": "number", "description": "第二个数"},
        },
        "required": ["a", "b"],
    }

    async def execute(self, a: float, b: float) -> ToolResult:
        return ToolResult(
            tool_name=self.name,
            success=True,
            result=a + b,
        )


class MockFailTool(ToolBase):
    name = "mock_fail"
    description = "总是失败的工具"
    parameters = {"type": "object", "properties": {}, "required": []}

    async def execute(self) -> ToolResult:
        raise ValueError("模拟执行失败")


# ── ToolResult 测试 ──


class TestToolResult:
    def test_success_result_to_llm_message(self):
        r = ToolResult(tool_name="calc", success=True, result=42)
        msg = r.to_llm_message(tool_call_id="call_001")
        assert msg["role"] == "tool"
        assert msg["tool_call_id"] == "call_001"
        assert msg["content"] == "42"

    def test_failure_result_to_llm_message(self):
        r = ToolResult(tool_name="calc", success=False, error="除以零")
        msg = r.to_llm_message(tool_call_id="call_002")
        assert msg["role"] == "tool"
        assert "除以零" in msg["content"]

    def test_sse_event(self):
        r = ToolResult(tool_name="search", success=True, result="找到了", duration_ms=123.4)
        event = r.to_sse_event()
        assert event["type"] == "tool_result"
        assert event["tool_name"] == "search"
        assert event["success"] is True
        assert event["duration_ms"] == 123.4


# ── ToolBase 测试 ──


class TestToolBase:
    @pytest.mark.asyncio
    async def test_safe_execute_success(self):
        tool = MockAddTool()
        result = await tool.safe_execute(a=3, b=4)
        assert result.success is True
        assert result.result == 7
        assert result.duration_ms > 0

    @pytest.mark.asyncio
    async def test_safe_execute_failure(self):
        tool = MockFailTool()
        result = await tool.safe_execute()
        assert result.success is False
        assert "ValueError" in result.error
        assert result.duration_ms > 0

    def test_to_openai_function(self):
        tool = MockAddTool()
        func_def = tool.to_openai_function()
        assert func_def["type"] == "function"
        assert func_def["function"]["name"] == "mock_add"
        assert "parameters" in func_def["function"]
        assert "a" in str(func_def["function"]["parameters"])

    @pytest.mark.asyncio
    async def test_direct_execute(self):
        tool = MockAddTool()
        result = await tool.execute(a=10, b=20)
        assert result.result == 30
