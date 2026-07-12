"""Mock 天气工具 — 返回模拟天气数据。

当前为 mock 实现，用于验证 Tool Calling 链路。
后续替换为真实天气 API 时，只需修改 execute() 内部逻辑，
工具接口 (name / description / parameters) 不变。
"""
from app.tools.base import ToolBase, ToolResult

# Mock 天气数据
_MOCK_WEATHER = {
    "北京": {"temp": 28, "condition": "晴", "humidity": 45, "wind": "北风 3级"},
    "上海": {"temp": 32, "condition": "多云", "humidity": 65, "wind": "东南风 4级"},
    "广州": {"temp": 34, "condition": "雷阵雨", "humidity": 80, "wind": "南风 2级"},
    "深圳": {"temp": 33, "condition": "阵雨", "humidity": 78, "wind": "西南风 3级"},
    "杭州": {"temp": 30, "condition": "阴", "humidity": 60, "wind": "东风 3级"},
    "成都": {"temp": 26, "condition": "小雨", "humidity": 75, "wind": "北风 2级"},
    "武汉": {"temp": 35, "condition": "晴", "humidity": 50, "wind": "南风 3级"},
    "西安": {"temp": 29, "condition": "多云", "humidity": 40, "wind": "东北风 2级"},
    "南京": {"temp": 31, "condition": "多云转阴", "humidity": 55, "wind": "东南风 4级"},
    "重庆": {"temp": 33, "condition": "晴", "humidity": 70, "wind": "西南风 2级"},
}


class WeatherMockTool(ToolBase):
    name = "weather_mock"
    description = (
        "查询指定城市的当前天气（Mock 数据）。"
        "支持的城市: 北京、上海、广州、深圳、杭州、成都、武汉、西安、南京、重庆。"
        "返回包含温度、天气状况、湿度和风力信息。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "city": {
                "type": "string",
                "description": "城市名称，如 '北京'、'上海'",
            },
        },
        "required": ["city"],
    }

    async def execute(self, city: str) -> ToolResult:
        weather = _MOCK_WEATHER.get(city)
        if weather is None:
            supported = "、".join(sorted(_MOCK_WEATHER.keys()))
            return ToolResult(
                tool_name=self.name,
                success=False,
                error=f"不支持的城市: {city}。当前支持: {supported}",
            )

        return ToolResult(
            tool_name=self.name,
            success=True,
            result={
                "city": city,
                "temperature_celsius": weather["temp"],
                "condition": weather["condition"],
                "humidity_percent": weather["humidity"],
                "wind": weather["wind"],
                "data_source": "mock",
            },
        )
