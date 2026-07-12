"""测试 ToolExecutor — 单个/批量执行、错误处理、并行执行。"""
import pytest

from app.tools.base import ToolBase, ToolResult
from app.tools.registry import ToolRegistry
from app.tools.executor import ToolExecutor


# ── Mock 工具 ──

class FastTool(ToolBase):
    name = "fast_tool"
    description = "快速工具"
    parameters = {
        "type": "object",
        "properties": {"value": {"type": "string"}},
        "required": ["value"],
    }

    async def execute(self, value: str) -> ToolResult:
        return ToolResult(tool_name=self.name, success=True, result=f"fast:{value}")


class SlowTool(ToolBase):
    name = "slow_tool"
    description = "慢速工具 (模拟 IO)"
    parameters = {
        "type": "object",
        "properties": {"delay": {"type": "number"}},
        "required": [],
    }

    async def execute(self, delay: float = 0.05) -> ToolResult:
        import asyncio
        await asyncio.sleep(delay)
        return ToolResult(tool_name=self.name, success=True, result=f"done after {delay}s")


class CrashTool(ToolBase):
    name = "crash_tool"
    description = "总是崩溃"
    parameters = {"type": "object", "properties": {}, "required": []}

    async def execute(self) -> ToolResult:
        raise RuntimeError("模拟崩溃")


# ── Fixtures ──

@pytest.fixture(autouse=True)
def reset():
    ToolRegistry.reset_instance()


@pytest.fixture
def executor():
    r = ToolRegistry.get_instance()
    r.register_many([FastTool(), SlowTool(), CrashTool()])
    return ToolExecutor(r)


# ── 测试 ──

class TestToolExecutorSingle:
    @pytest.mark.asyncio
    async def test_execute_success(self, executor):
        r = await executor.execute("fast_tool", {"value": "hello"})
        assert r.success is True
        assert r.result == "fast:hello"
        assert r.duration_ms > 0

    @pytest.mark.asyncio
    async def test_execute_unregistered_tool(self, executor):
        r = await executor.execute("ghost_tool", {})
        assert r.success is False
        assert "未注册" in r.error

    @pytest.mark.asyncio
    async def test_execute_crash_tool(self, executor):
        r = await executor.execute("crash_tool", {})
        assert r.success is False
        assert "RuntimeError" in r.error


class TestToolExecutorBatch:
    @pytest.mark.asyncio
    async def test_execute_batch_parallel(self, executor):
        tool_calls = [
            {"id": "c1", "function": {"name": "fast_tool", "arguments": '{"value": "a"}'}},
            {"id": "c2", "function": {"name": "fast_tool", "arguments": '{"value": "b"}'}},
        ]
        results = await executor.execute_batch(tool_calls, parallel=True)
        assert len(results) == 2
        assert all(r.success for r in results)
        assert results[0].result == "fast:a"
        assert results[1].result == "fast:b"

    @pytest.mark.asyncio
    async def test_execute_batch_sequential(self, executor):
        tool_calls = [
            {"id": "c1", "function": {"name": "fast_tool", "arguments": '{"value": "x"}'}},
        ]
        results = await executor.execute_batch(tool_calls, parallel=False)
        assert len(results) == 1
        assert results[0].success is True

    @pytest.mark.asyncio
    async def test_execute_batch_empty(self, executor):
        results = await executor.execute_batch([])
        assert results == []

    @pytest.mark.asyncio
    async def test_batch_one_crash_doesnt_kill_others(self, executor):
        tool_calls = [
            {"id": "c1", "function": {"name": "fast_tool", "arguments": '{"value": "ok"}'}},
            {"id": "c2", "function": {"name": "crash_tool", "arguments": "{}"}},
            {"id": "c3", "function": {"name": "fast_tool", "arguments": '{"value": "also ok"}'}},
        ]
        results = await executor.execute_batch(tool_calls, parallel=True)
        assert len(results) == 3
        assert results[0].success is True
        assert results[1].success is False
        assert results[2].success is True

    @pytest.mark.asyncio
    async def test_batch_bad_json_arguments(self, executor):
        tool_calls = [
            {"id": "c1", "function": {"name": "fast_tool", "arguments": "not valid json"}},
        ]
        results = await executor.execute_batch(tool_calls)
        assert len(results) == 1
        assert results[0].success is False
        assert "JSON 解析失败" in results[0].error

    @pytest.mark.asyncio
    async def test_batch_parallel_is_faster_than_sequential(self, executor):
        tool_calls = [
            {"id": "c1", "function": {"name": "slow_tool", "arguments": '{"delay": 0.05}'}},
            {"id": "c2", "function": {"name": "slow_tool", "arguments": '{"delay": 0.05}'}},
            {"id": "c3", "function": {"name": "slow_tool", "arguments": '{"delay": 0.05}'}},
        ]

        import time
        t0 = time.perf_counter()
        await executor.execute_batch(tool_calls, parallel=True)
        parallel_time = time.perf_counter() - t0

        t0 = time.perf_counter()
        await executor.execute_batch(tool_calls, parallel=False)
        sequential_time = time.perf_counter() - t0

        # 并行应远快于顺序 (3 × 0.05s ≈ 0.15s vs ~0.05s)
        assert parallel_time < sequential_time * 0.7


class TestToolExecutorStats:
    def test_get_stats(self, executor):
        stats = executor.get_stats()
        assert stats["registered_tools"] == 3
        assert "fast_tool" in stats["available_tools"]
        assert "slow_tool" in stats["available_tools"]
        assert "crash_tool" in stats["available_tools"]
