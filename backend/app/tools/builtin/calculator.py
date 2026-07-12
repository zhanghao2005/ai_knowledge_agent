"""
计算器工具 — 安全的数学表达式求值。

使用 ast.parse() 白名单方式替代 eval()，
只允许安全的数学运算，拒绝任意代码执行。
"""
import ast
import math
import operator
import logging

from app.tools.base import ToolBase, ToolResult

logger = logging.getLogger(__name__)

# 白名单：允许的 AST 节点类型
_ALLOWED_NODES: set[type] = {
    ast.Expression,
    ast.Constant,       # 数字常量 (Python 3.8+)
    ast.Num,            # 数字常量 (Python 3.7-)
    ast.UnaryOp,
    ast.UAdd,           # +x
    ast.USub,           # -x
    ast.BinOp,
    ast.Add,
    ast.Sub,
    ast.Mult,
    ast.Div,
    ast.FloorDiv,
    ast.Mod,
    ast.Pow,
    ast.Call,
    ast.Name,           # 常量名: pi, e
}

# 白名单：允许的数学函数
_ALLOWED_FUNCTIONS: dict[str, object] = {
    "abs": abs,
    "round": round,
    "min": min,
    "max": max,
    "pow": pow,
    "sqrt": math.sqrt,
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "log": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "ceil": math.ceil,
    "floor": math.floor,
    "pi": math.pi,
    "e": math.e,
}

# 允许的运算符
_OPERATORS: dict[type, object] = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
    ast.USub: operator.neg,
    ast.UAdd: operator.pos,
}


def _safe_eval(expression: str) -> float:
    """安全求值数学表达式。

    只允许白名单内的 AST 节点和数学函数，
    拒绝任意 Python 代码。
    """
    # 预处理：支持中文括号和常见替代字符
    expr = expression.strip()
    expr = expr.replace("（", "(").replace("）", ")")
    expr = expr.replace("×", "*").replace("÷", "/").replace("^", "**")

    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise ValueError(f"表达式语法错误: {e.msg} (位置: {e.offset})")

    validator = _ExpressionValidator()
    validator.visit(tree)

    return _evaluate_node(tree.body)


class _ExpressionValidator(ast.NodeVisitor):
    """遍历 AST，拒绝不在白名单中的节点类型。"""

    def generic_visit(self, node):
        if type(node) not in _ALLOWED_NODES:
            raise ValueError(
                f"不安全的操作: {type(node).__name__}，表达式只能包含数学运算"
            )
        super().generic_visit(node)

    def visit_Name(self, node):
        """只允许引用白名单中的常量名 (pi, e 等)。"""
        if node.id not in _ALLOWED_FUNCTIONS:
            raise ValueError(
                f"不支持的名称: {node.id}，表达式只能包含数学运算和内置函数"
            )

    def visit_Call(self, node):
        """只允许调用白名单中的数学函数。"""
        if isinstance(node.func, ast.Name):
            if node.func.id not in _ALLOWED_FUNCTIONS:
                raise ValueError(
                    f"不支持的函数: {node.func.id}()，"
                    f"可用函数: {', '.join(sorted(_ALLOWED_FUNCTIONS.keys()))}"
                )
        else:
            raise ValueError("不支持嵌套函数调用")
        for arg in node.args:
            self.visit(arg)


def _evaluate_node(node) -> float:
    """递归求值 AST 节点。"""
    if isinstance(node, ast.Expression):
        return _evaluate_node(node.body)
    elif isinstance(node, ast.Constant):
        return node.value
    elif isinstance(node, ast.Num):
        return node.n
    elif isinstance(node, ast.UnaryOp):
        op_func = _OPERATORS.get(type(node.op))
        if op_func is None:
            raise ValueError(f"不支持的运算符: {type(node.op).__name__}")
        return op_func(_evaluate_node(node.operand))
    elif isinstance(node, ast.BinOp):
        op_func = _OPERATORS.get(type(node.op))
        if op_func is None:
            raise ValueError(f"不支持的运算符: {type(node.op).__name__}")
        left = _evaluate_node(node.left)
        right = _evaluate_node(node.right)
        return op_func(left, right)
    elif isinstance(node, ast.Name):
        # 常量引用: pi, e 等
        value = _ALLOWED_FUNCTIONS.get(node.id)
        if value is None:
            raise ValueError(f"未定义的名称: {node.id}")
        return value
    elif isinstance(node, ast.Call):
        func_name = node.func.id
        func = _ALLOWED_FUNCTIONS[func_name]
        args = [_evaluate_node(arg) for arg in node.args]
        return func(*args)
    else:
        raise ValueError(f"无法求值的节点: {type(node).__name__}")


class CalculatorTool(ToolBase):
    name = "calculator"
    description = (
        "执行数学计算。支持四则运算 (+, -, *, /)、幂运算 (**)、取余 (%)、"
        "取整 (//)，以及常用数学函数 (sqrt, sin, cos, tan, log, log2, log10, "
        "exp, ceil, floor, abs, round, min, max, pow)。"
        "常量: pi (圆周率), e (自然常数)。"
        "示例: 'sqrt(16) + 3 * 2', 'sin(pi / 2)', 'log2(256)'"
    )
    parameters = {
        "type": "object",
        "properties": {
            "expression": {
                "type": "string",
                "description": "要计算的数学表达式，如 '3 * (4 + 5)', 'sqrt(144)', 'sin(pi/2)'",
            },
        },
        "required": ["expression"],
    }

    async def execute(self, expression: str) -> ToolResult:
        """安全求值数学表达式。"""
        result = _safe_eval(expression)

        # 整数则去掉小数点
        if isinstance(result, float) and result == int(result) and abs(result) < 1e15:
            result = int(result)

        return ToolResult(
            tool_name=self.name,
            success=True,
            result=result,
        )
