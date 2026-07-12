"""
工具注册中心 — 单例，全局唯一。

职责: 维护 tool_name → ToolBase 实例的映射，
     将 AgentConfig.tools (字符串列表) 转为 OpenAI function 定义列表。

设计:
- 单例模式: 应用启动时注册一次，运行时只读
- 线程安全: 启动阶段写入，运行阶段只读，无竞态
- 纯内存: 不依赖任何外部存储
"""
import logging
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from app.tools.base import ToolBase

logger = logging.getLogger(__name__)


class ToolRegistry:
    """工具注册中心 — 单例。

    用法:
        registry = ToolRegistry.get_instance()
        registry.register(CalculatorTool())
        registry.register(CurrentTimeTool())

        # 根据 Agent 配置的工具名列表获取 OpenAI function 定义
        functions = registry.get_functions(["calculator", "current_time"])
    """

    _instance: "ToolRegistry | None" = None

    def __init__(self):
        self._tools: dict[str, "ToolBase"] = {}

    @classmethod
    def get_instance(cls) -> "ToolRegistry":
        """获取全局唯一实例。"""
        if cls._instance is None:
            cls._instance = cls()
        return cls._instance

    @classmethod
    def reset_instance(cls) -> None:
        """重置单例 — 仅用于测试。"""
        cls._instance = None

    # ──────────────── 注册 / 注销 ────────────────

    def register(self, tool: "ToolBase") -> None:
        """注册一个工具实例。

        如果同名工具已存在，打印警告但不覆盖（先注册的优先）。
        """
        if tool.name in self._tools:
            logger.warning(
                "工具名冲突: %s 已注册 (已有: %s，忽略: %s)",
                tool.name,
                type(self._tools[tool.name]).__name__,
                type(tool).__name__,
            )
            return
        self._tools[tool.name] = tool
        logger.info("工具已注册: %s (类型: %s)", tool.name, type(tool).__name__)

    def register_many(self, tools: list["ToolBase"]) -> None:
        """批量注册工具。"""
        for tool in tools:
            self.register(tool)

    def unregister(self, name: str) -> None:
        """注销工具 — 运行时热更新用。"""
        self._tools.pop(name, None)
        logger.info("工具已注销: %s", name)

    # ──────────────── 查询 ────────────────

    def get(self, name: str) -> "ToolBase | None":
        """按名称获取工具实例。返回 None 表示未注册。"""
        return self._tools.get(name)

    def get_required(self, name: str) -> "ToolBase":
        """按名称获取工具实例，不存在时抛出异常。"""
        tool = self._tools.get(name)
        if tool is None:
            available = ", ".join(sorted(self._tools.keys())) or "(无)"
            raise KeyError(
                f"工具 '{name}' 未注册。可用工具: {available}"
            )
        return tool

    def get_all(self) -> list["ToolBase"]:
        """获取所有已注册的工具实例。"""
        return list(self._tools.values())

    def list_names(self) -> list[str]:
        """列出所有已注册的工具名称。"""
        return sorted(self._tools.keys())

    # ──────────────── 核心方法 ────────────────

    def get_functions(self, names: list[str] | None = None) -> list[dict]:
        """将工具名列表转为 OpenAI function calling 格式的函数定义列表。

        这是 AgentConfig.tools (DB JSONB) 和 LLM API 之间的桥梁。

        Args:
            names: 工具名列表。传 None 时返回所有已注册工具。
                   列表中不存在的工具名会被跳过并打印警告。

        Returns:
            OpenAI-compatible function definitions:
            [{"type": "function", "function": {"name": "...", "description": "...", "parameters": {...}}}]
        """
        if names is None:
            tools = self._tools.values()
        else:
            tools = []
            for name in names:
                if isinstance(name, str):
                    tool = self._tools.get(name)
                    if tool:
                        tools.append(tool)
                    else:
                        logger.warning("Agent 引用了未注册的工具: %s，已跳过", name)

        return [tool.to_openai_function() for tool in tools]

    def __len__(self) -> int:
        return len(self._tools)

    def __contains__(self, name: str) -> bool:
        return name in self._tools

    def __repr__(self) -> str:
        return f"ToolRegistry({len(self._tools)} tools: {', '.join(self.list_names())})"
