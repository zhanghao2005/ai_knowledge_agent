"""测试 CurrentTimeTool。"""
import pytest

from app.tools.builtin.current_time import CurrentTimeTool


class TestCurrentTimeTool:
    @pytest.mark.asyncio
    async def test_execute_utc_default(self):
        tool = CurrentTimeTool()
        r = await tool.execute()
        assert r.success is True
        assert "datetime" in r.result
        assert "iso" in r.result
        assert "weekday_cn" in r.result
        assert "timestamp" in r.result

    @pytest.mark.asyncio
    async def test_execute_beijing_time(self):
        tool = CurrentTimeTool()
        r = await tool.execute(timezone_offset="+08:00")
        assert r.success is True
        assert "+08:00" in r.result["timezone"]

    @pytest.mark.asyncio
    async def test_execute_negative_offset(self):
        tool = CurrentTimeTool()
        r = await tool.execute(timezone_offset="-05:00")
        assert r.success is True

    @pytest.mark.asyncio
    async def test_execute_invalid_offset(self):
        tool = CurrentTimeTool()
        r = await tool.execute(timezone_offset="invalid")
        assert r.success is False
        assert "无效的时区格式" in r.error

    def test_weekday_cn(self):
        tool = CurrentTimeTool()
        assert tool._weekday_cn(0) == "星期一"
        assert tool._weekday_cn(6) == "星期日"

    def test_to_openai_function(self):
        tool = CurrentTimeTool()
        func = tool.to_openai_function()
        assert func["function"]["name"] == "current_time"
        # 无 required 参数
        assert "timezone_offset" in str(func["function"]["parameters"])
