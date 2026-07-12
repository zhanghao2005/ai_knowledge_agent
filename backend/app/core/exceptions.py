"""
全局业务异常定义。

每种异常对应一个 HTTP 状态码和错误码，
被全局异常处理器捕获后自动转成统一响应格式。
"""


class BusinessException(Exception):
    """业务异常基类。

    所有自定义异常都继承它，方便全局异常处理器统一捕获。
    """

    def __init__(self, message: str, code: int = 400):
        self.message = message
        self.code = code


class NotFoundException(BusinessException):
    """资源不存在 (404)"""

    def __init__(self, message: str = "资源不存在"):
        super().__init__(message, code=404)


class ValidationException(BusinessException):
    """参数校验失败 (422)"""

    def __init__(self, message: str = "参数校验失败"):
        super().__init__(message, code=422)


class UnauthorizedException(BusinessException):
    """未授权 (401)"""

    def __init__(self, message: str = "未授权访问"):
        super().__init__(message, code=401)


class ForbiddenException(BusinessException):
    """无权限 (403)"""

    def __init__(self, message: str = "无访问权限"):
        super().__init__(message, code=403)
