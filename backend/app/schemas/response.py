"""
统一 API 响应模型。

所有接口返回都必须用这个格式：
{
    "code": 0,           # 0=成功，非0=错误
    "message": "ok",
    "data": {...},
    "request_id": "uuid"
}
"""
from typing import Any, Generic, TypeVar
from uuid import uuid4

from pydantic import BaseModel, Field

T = TypeVar("T")


class APIResponse(BaseModel, Generic[T]):
    """统一响应模型"""

    code: int = Field(default=0, description="状态码，0 表示成功，非 0 表示错误")
    message: str = Field(default="ok", description="提示信息")
    data: T | None = Field(default=None, description="响应数据")
    request_id: str = Field(
        default_factory=lambda: str(uuid4()),
        description="请求追踪 ID",
    )

    @classmethod
    def success(cls, data: Any = None, message: str = "ok") -> "APIResponse":
        """快捷构造成功响应"""
        return cls(code=0, message=message, data=data)

    @classmethod
    def error(cls, code: int, message: str, data: Any = None) -> "APIResponse":
        """快捷构造错误响应"""
        return cls(code=code, message=message, data=data)
