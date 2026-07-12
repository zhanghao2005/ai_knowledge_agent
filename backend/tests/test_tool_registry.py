"""测试 ToolRegistry — 注册、查询、get_functions 核心逻辑。"""
import pytest

from app.tools.base import ToolBase, ToolResult
from app.tools.registry import ToolRegistry


# ── 测试用 Mock 工具 ──

class ToolA(ToolBase):
    name = "tool_a"
    description = "工具 A"
    parameters = {
        "type": "object",
        "properties": {"x": {"type": "string"}},
        "required": ["x"],
    }

    async def execute(self, x: str) -> ToolResult:
        return ToolResult(tool_name=self.name, success=True, result=x.upper())


class ToolB(ToolBase):
    name = "tool_b"
    description = "工具 B"
    parameters = {"type": "object", "properties": {}, "required": []}

    async def execute(self) -> ToolResult:
        return ToolResult(tool_name=self.name, success=True, result="B done")


# ── 每个测试前重置单例 ──

@pytest.fixture(autouse=True)
def reset_registry():
    ToolRegistry.reset_instance()


class TestToolRegistrySingleton:
    def test_same_instance(self):
        r1 = ToolRegistry.get_instance()
        r2 = ToolRegistry.get_instance()
        assert r1 is r2

    def test_reset(self):
        r1 = ToolRegistry.get_instance()
        r1.register(ToolA())
        ToolRegistry.reset_instance()
        r2 = ToolRegistry.get_instance()
        assert len(r2) == 0


class TestToolRegistryRegister:
    def test_register_one(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        assert len(r) == 1
        assert "tool_a" in r

    def test_register_duplicate(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        r.register(ToolA())  # 第二次注册
        assert len(r) == 1  # 不会重复

    def test_register_many(self):
        r = ToolRegistry.get_instance()
        r.register_many([ToolA(), ToolB()])
        assert len(r) == 2

    def test_unregister(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        r.unregister("tool_a")
        assert len(r) == 0
        assert "tool_a" not in r

    def test_unregister_nonexistent(self):
        r = ToolRegistry.get_instance()
        r.unregister("ghost")  # 不抛异常


class TestToolRegistryQuery:
    def test_get_existing(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        tool = r.get("tool_a")
        assert tool is not None
        assert tool.name == "tool_a"

    def test_get_nonexistent(self):
        r = ToolRegistry.get_instance()
        assert r.get("ghost") is None

    def test_get_required_existing(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        tool = r.get_required("tool_a")
        assert tool.name == "tool_a"

    def test_get_required_nonexistent(self):
        r = ToolRegistry.get_instance()
        with pytest.raises(KeyError, match="未注册"):
            r.get_required("ghost")

    def test_list_names(self):
        r = ToolRegistry.get_instance()
        r.register_many([ToolA(), ToolB()])
        assert r.list_names() == ["tool_a", "tool_b"]


class TestToolRegistryGetFunctions:
    def test_get_all_functions(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        funcs = r.get_functions()  # None → 所有已注册
        assert len(funcs) == 1
        assert funcs[0]["type"] == "function"
        assert funcs[0]["function"]["name"] == "tool_a"

    def test_get_specific_functions(self):
        r = ToolRegistry.get_instance()
        r.register_many([ToolA(), ToolB()])
        funcs = r.get_functions(["tool_b"])  # 只要 tool_b
        assert len(funcs) == 1
        assert funcs[0]["function"]["name"] == "tool_b"

    def test_skip_unknown_tool_name(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        funcs = r.get_functions(["tool_a", "ghost_tool"])
        assert len(funcs) == 1  # ghost 被跳过
        assert funcs[0]["function"]["name"] == "tool_a"

    def test_empty_names_list(self):
        r = ToolRegistry.get_instance()
        r.register(ToolA())
        funcs = r.get_functions([])
        assert funcs == []

    def test_all_unknown_names(self):
        r = ToolRegistry.get_instance()
        funcs = r.get_functions(["a", "b"])
        assert funcs == []
