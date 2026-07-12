"""测试 CalculatorTool — 数学计算 + 安全防护。"""
import pytest

from app.tools.builtin.calculator import CalculatorTool, _safe_eval


# ── _safe_eval 内部函数测试 ──

class TestSafeEval:
    def test_basic_arithmetic(self):
        assert _safe_eval("1 + 2") == 3
        assert _safe_eval("10 - 3") == 7
        assert _safe_eval("4 * 5") == 20
        assert _safe_eval("100 / 4") == 25
        assert _safe_eval("2 ** 10") == 1024

    def test_complex_expression(self):
        assert _safe_eval("(123 + 456) * 0.3") == 173.7
        assert _safe_eval("3 * (4 + 5) - 6 / 2") == 24

    def test_math_functions(self):
        assert _safe_eval("sqrt(144)") == 12
        assert _safe_eval("abs(-42)") == 42
        assert _safe_eval("ceil(3.14)") == 4
        assert _safe_eval("floor(3.14)") == 3
        assert _safe_eval("round(3.14159, 2)") == 3.14

    def test_constants(self):
        assert _safe_eval("pi") == pytest.approx(3.14159, rel=0.001)
        assert _safe_eval("e") == pytest.approx(2.71828, rel=0.001)

    def test_chinese_brackets(self):
        assert _safe_eval("3 × (4 ＋ 5)".replace("＋", "+")) == 27
        assert _safe_eval("3 ×（4 ＋ 5）".replace("＋", "+")) == 27

    def test_power_caret(self):
        assert _safe_eval("2 ^ 3".replace("^", "**")) == 8
        assert _safe_eval("2 ** 3") == 8

    # ── 安全防护 ──

    def test_reject_import(self):
        with pytest.raises(ValueError):
            _safe_eval("__import__('os').system('dir')")

    def test_reject_exec(self):
        with pytest.raises(ValueError):
            _safe_eval("exec('print(1)')")

    def test_reject_attribute_access(self):
        with pytest.raises(ValueError):
            _safe_eval("().__class__.__bases__[0].__subclasses__()")

    def test_reject_lambda(self):
        with pytest.raises(ValueError):
            _safe_eval("(lambda x: x)(1)")

    def test_reject_unknown_function(self):
        with pytest.raises(ValueError, match="不支持的函数"):
            _safe_eval("open('/etc/passwd')")

    def test_reject_syntax_error(self):
        with pytest.raises(ValueError, match="语法错误"):
            _safe_eval("3 +")


# ── CalculatorTool 集成测试 ──

class TestCalculatorTool:
    @pytest.mark.asyncio
    async def test_execute_simple(self):
        tool = CalculatorTool()
        r = await tool.execute(expression="2 + 2")
        assert r.success is True
        assert r.result == 4

    @pytest.mark.asyncio
    async def test_execute_integer_result(self):
        tool = CalculatorTool()
        r = await tool.execute(expression="10 / 2")
        assert r.result == 5
        assert isinstance(r.result, int)

    @pytest.mark.asyncio
    async def test_execute_via_safe_execute(self):
        tool = CalculatorTool()
        r = await tool.safe_execute(expression="3.14 * 2")
        assert r.success is True
        assert r.duration_ms > 0

    @pytest.mark.asyncio
    async def test_execute_bad_input(self):
        tool = CalculatorTool()
        r = await tool.safe_execute(expression="__import__('os')")
        assert r.success is False
        assert "ValueError" in r.error

    def test_to_openai_function(self):
        tool = CalculatorTool()
        func = tool.to_openai_function()
        assert func["function"]["name"] == "calculator"
        assert "expression" in str(func["function"]["parameters"])
