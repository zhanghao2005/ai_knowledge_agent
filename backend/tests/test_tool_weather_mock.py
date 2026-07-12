"""测试 WeatherMockTool。"""
import pytest

from app.tools.builtin.weather_mock import WeatherMockTool


class TestWeatherMockTool:
    @pytest.mark.asyncio
    async def test_execute_known_city(self):
        tool = WeatherMockTool()
        r = await tool.execute(city="北京")
        assert r.success is True
        assert r.result["city"] == "北京"
        assert "temperature_celsius" in r.result
        assert "condition" in r.result
        assert r.result["data_source"] == "mock"

    @pytest.mark.asyncio
    async def test_execute_unknown_city(self):
        tool = WeatherMockTool()
        r = await tool.execute(city="火星")
        assert r.success is False
        assert "不支持的城市" in r.error
        assert "北京" in r.error  # 提示了可用城市

    @pytest.mark.asyncio
    async def test_all_supported_cities(self):
        tool = WeatherMockTool()
        cities = ["北京", "上海", "广州", "深圳", "杭州", "成都", "武汉", "西安", "南京", "重庆"]
        for city in cities:
            r = await tool.execute(city=city)
            assert r.success is True, f"{city} should be supported"

    @pytest.mark.asyncio
    async def test_execute_via_safe_execute(self):
        tool = WeatherMockTool()
        r = await tool.safe_execute(city="上海")
        assert r.success is True
        assert r.duration_ms > 0

    def test_to_openai_function(self):
        tool = WeatherMockTool()
        func = tool.to_openai_function()
        assert func["function"]["name"] == "weather_mock"
        assert "city" in str(func["function"]["parameters"])
