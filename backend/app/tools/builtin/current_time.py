"""当前时间工具 — 获取当前日期和时间。"""
from datetime import datetime, timezone, timedelta

from app.tools.base import ToolBase, ToolResult


class CurrentTimeTool(ToolBase):
    name = "current_time"
    description = (
        "获取当前日期和时间。可以指定时区偏移量。"
        "返回 ISO 8601 格式的时间字符串。"
    )
    parameters = {
        "type": "object",
        "properties": {
            "timezone_offset": {
                "type": "string",
                "description": (
                    "时区偏移量，如 '+08:00' (北京时间), '+00:00' (UTC), "
                    "'-05:00' (美东时间)。不传则默认使用 UTC"
                ),
            },
        },
        "required": [],
    }

    async def execute(self, timezone_offset: str | None = None) -> ToolResult:
        if timezone_offset:
            try:
                # 解析 ±HH:MM 格式
                sign = 1 if timezone_offset[0] != "-" else -1
                offset_str = timezone_offset[1:] if timezone_offset[0] in "+-" else timezone_offset
                parts = offset_str.split(":")
                hours = int(parts[0])
                minutes = int(parts[1]) if len(parts) > 1 else 0
                tz = timezone(timedelta(hours=sign * hours, minutes=sign * minutes))
            except (ValueError, IndexError):
                return ToolResult(
                    tool_name=self.name,
                    success=False,
                    error=f"无效的时区格式: {timezone_offset}，请使用 ±HH:MM 格式，如 '+08:00'",
                )
        else:
            tz = timezone.utc

        now = datetime.now(tz)
        result = {
            "datetime": now.strftime("%Y-%m-%d %H:%M:%S"),
            "iso": now.isoformat(),
            "timezone": str(tz),
            "weekday": now.strftime("%A"),
            "weekday_cn": self._weekday_cn(now.weekday()),
            "timestamp": int(now.timestamp()),
        }
        return ToolResult(tool_name=self.name, success=True, result=result)

    @staticmethod
    def _weekday_cn(weekday: int) -> str:
        return ["星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日"][weekday]
