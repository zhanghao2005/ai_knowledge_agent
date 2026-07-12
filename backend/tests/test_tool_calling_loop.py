"""测试 FunctionCallingLoop — mock LLM 客户端验证核心循环逻辑。"""
import json
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from app.tools.base import ToolBase, ToolResult
from app.tools.registry import ToolRegistry
from app.tools.executor import ToolExecutor
from app.tool_calling.loop import FunctionCallingLoop, _sse


# ── Mock 工具 ──

class EchoTool(ToolBase):
    name = "echo"
    description = "回声工具"
    parameters = {
        "type": "object",
        "properties": {"text": {"type": "string"}},
        "required": ["text"],
    }

    async def execute(self, text: str) -> ToolResult:
        return ToolResult(tool_name=self.name, success=True, result=f"ECHO: {text}")


# ── Fixtures ──

@pytest.fixture(autouse=True)
def reset():
    ToolRegistry.reset_instance()


@pytest.fixture
def loop():
    r = ToolRegistry.get_instance()
    r.register(EchoTool())
    executor = ToolExecutor(r)
    client = AsyncMock()
    return FunctionCallingLoop(client=client, registry=r, executor=executor)


# ── 辅助函数 ──

def make_mock_response(content=None, tool_calls=None, finish_reason="stop"):
    """构造 mock 的非流式 LLM 响应。"""
    msg = MagicMock()
    msg.content = content
    msg.tool_calls = tool_calls

    choice = MagicMock()
    choice.message = msg
    choice.finish_reason = finish_reason

    resp = MagicMock()
    resp.choices = [choice]
    return resp


def make_mock_tool_call(id_, name, arguments):
    """构造 mock 的 tool_call 对象。"""
    func = MagicMock()
    func.name = name
    func.arguments = json.dumps(arguments) if isinstance(arguments, dict) else arguments
    tc = MagicMock()
    tc.id = id_
    tc.function = func
    return tc


# ── SSE 工具函数测试 ──

class TestSSEHelper:
    def test_sse_format(self):
        result = _sse({"type": "chunk", "content": "hello"})
        assert result.startswith("data: ")
        assert result.endswith("\n\n")
        parsed = json.loads(result[6:].strip())
        assert parsed["type"] == "chunk"
        assert parsed["content"] == "hello"


# ── 非流式测试 ──

class TestFunctionCallingLoopRun:
    @pytest.mark.asyncio
    async def test_direct_answer_no_tools(self, loop):
        """LLM 直接回答，不调用工具。"""
        loop.client.chat.completions.create.return_value = make_mock_response(
            content="直接回答", finish_reason="stop"
        )

        result = await loop.run(
            messages=[{"role": "user", "content": "你好"}],
            tools=None,
        )
        assert result["answer"] == "直接回答"
        assert result["tool_calls"] == []
        assert result["iterations"] == 1

    @pytest.mark.asyncio
    async def test_single_tool_call(self, loop):
        """LLM 调用一次工具后回答。"""
        # 第一次: tool_call
        # 第二次: 最终回答
        loop.client.chat.completions.create.side_effect = [
            make_mock_response(
                content=None,
                tool_calls=[make_mock_tool_call("call_1", "echo", {"text": "hello"})],
                finish_reason="tool_calls",
            ),
            make_mock_response(
                content="工具返回: ECHO: hello",
                finish_reason="stop",
            ),
        ]

        result = await loop.run(
            messages=[{"role": "user", "content": "echo hello"}],
            tools=[EchoTool().to_openai_function()],
        )

        assert result["answer"] == "工具返回: ECHO: hello"
        assert len(result["tool_calls"]) == 1
        assert result["tool_calls"][0]["tool_name"] == "echo"
        assert result["tool_calls"][0]["result"] == "ECHO: hello"
        assert result["iterations"] == 2

    @pytest.mark.asyncio
    async def test_max_iterations_exceeded(self, loop):
        """达到最大迭代次数后强制终止。"""
        loop.max_iterations = 2

        # 每次都是 tool_call → 永远不会 stop
        loop.client.chat.completions.create.return_value = make_mock_response(
            content=None,
            tool_calls=[make_mock_tool_call("call_x", "echo", {"text": "x"})],
            finish_reason="tool_calls",
        )

        result = await loop.run(
            messages=[{"role": "user", "content": "loop"}],
            tools=[EchoTool().to_openai_function()],
        )

        assert result["iterations"] == 2
        assert "已终止" in result["answer"]


# ── 流式测试 ──

class TestFunctionCallingLoopRunStream:
    @pytest.mark.asyncio
    async def test_stream_direct_answer(self, loop):
        """流式: LLM 直接回答（无工具调用）。"""
        # 构造 mock 流式响应
        async def mock_stream():
            for token in ["直接", "回答"]:
                delta = MagicMock()
                delta.content = token
                delta.tool_calls = None
                chunk = MagicMock()
                chunk.choices = [MagicMock()]
                chunk.choices[0].delta = delta
                chunk.choices[0].finish_reason = None
                yield chunk
            # 最后一个 chunk
            delta = MagicMock()
            delta.content = None
            delta.tool_calls = None
            chunk = MagicMock()
            chunk.choices = [MagicMock()]
            chunk.choices[0].delta = delta
            chunk.choices[0].finish_reason = "stop"
            yield chunk

        loop.client.chat.completions.create.return_value = mock_stream()

        events = []
        async for event in loop.run_stream(
            messages=[{"role": "user", "content": "你好"}],
            tools=None,
        ):
            events.append(event)

        # 应有 chunk 事件 + done 事件
        assert len(events) >= 3
        # 最后一个事件应为 done
        last = json.loads(events[-1][6:].strip())
        assert last["type"] == "done"
        assert "直接回答" in last["answer"]

    @pytest.mark.asyncio
    async def test_stream_with_tool_call(self, loop):
        """流式: LLM 先调用工具，再回答。"""
        call_id = "call_s1"

        # 第一轮 stream: 返回 tool_calls
        async def mock_stream_1():
            delta = MagicMock()
            delta.content = None

            # tool_calls delta — 模拟分片传输
            tc_delta = MagicMock()
            tc_delta.index = 0
            tc_delta.id = call_id
            tc_delta.function = MagicMock()
            tc_delta.function.name = "echo"
            tc_delta.function.arguments = '{"text":'
            delta.tool_calls = [tc_delta]

            chunk = MagicMock()
            chunk.choices = [MagicMock()]
            chunk.choices[0].delta = delta
            chunk.choices[0].finish_reason = None
            yield chunk

            # 第二片 arguments
            delta2 = MagicMock()
            delta2.content = None
            tc_delta2 = MagicMock()
            tc_delta2.index = 0
            tc_delta2.id = None
            tc_delta2.function = MagicMock()
            tc_delta2.function.name = None
            tc_delta2.function.arguments = ' "world"}'
            delta2.tool_calls = [tc_delta2]

            chunk2 = MagicMock()
            chunk2.choices = [MagicMock()]
            chunk2.choices[0].delta = delta2
            chunk2.choices[0].finish_reason = "tool_calls"
            yield chunk2

        # 第二轮 stream: 最终回答
        async def mock_stream_2():
            delta = MagicMock()
            delta.content = "结果是: ECHO: world"
            delta.tool_calls = None
            chunk = MagicMock()
            chunk.choices = [MagicMock()]
            chunk.choices[0].delta = delta
            chunk.choices[0].finish_reason = "stop"
            yield chunk

        loop.client.chat.completions.create.side_effect = [
            mock_stream_1(),
            mock_stream_2(),
        ]

        events = []
        async for event in loop.run_stream(
            messages=[{"role": "user", "content": "echo world"}],
            tools=[EchoTool().to_openai_function()],
        ):
            events.append(event)

        # 解析所有事件
        parsed = [json.loads(e[6:].strip()) for e in events]

        # 应该有 tool_call 事件
        tool_call_events = [p for p in parsed if p["type"] == "tool_call"]
        assert len(tool_call_events) == 1
        assert tool_call_events[0]["name"] == "echo"

        # 应该有 tool_result 事件
        tool_result_events = [p for p in parsed if p["type"] == "tool_result"]
        assert len(tool_result_events) == 1
        assert tool_result_events[0]["success"] is True

        # 最后一个应该是 done
        assert parsed[-1]["type"] == "done"
