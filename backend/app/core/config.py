"""核心配置模块 — 生产级校验，fail-fast 启动。"""
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

# 项目根目录（backend/）
PROJECT_ROOT = Path(__file__).parent.parent.parent


class Settings(BaseSettings):
    """应用配置 — 所有必填项缺失时启动报错。"""

    # ── 运行环境 ──
    ENV: Literal["dev", "staging", "prod"] = Field(
        "dev", description="运行环境: dev / staging / prod"
    )
    APP_NAME: str = Field("AI Knowledge Agent OS")
    APP_VERSION: str = Field("0.1.0")
    DEBUG: bool = Field(True, description="调试模式，生产环境必须为 False")
    LOG_LEVEL: str = Field("INFO", description="日志级别")

    # ── 数据库 ──
    DATABASE_URL: str = Field(
        "postgresql+asyncpg://postgres:postgres@127.0.0.1:5432/ai_knowledge",
        description="异步数据库连接串",
    )
    DB_POOL_SIZE: int = Field(10, ge=5, le=50, description="连接池大小")
    DB_MAX_OVERFLOW: int = Field(20, ge=0, le=100)
    DB_POOL_RECYCLE: int = Field(3600, description="连接回收时间(秒)")

    # ── DashScope (阿里云) ──
    DASHSCOPE_API_KEY: str = Field(
        ..., description="DashScope API Key，从阿里云百炼控制台获取"
    )
    DASHSCOPE_BASE_URL: str = Field(
        "https://dashscope.aliyuncs.com/compatible-mode/v1"
    )
    EMBEDDING_MODEL: str = Field("text-embedding-v2")
    EMBEDDING_DIM: int = Field(1536, ge=128, le=4096)
    LLM_MODEL: str = Field("qwen-plus")
    LLM_MAX_TOKENS: int = Field(2000, ge=100, le=8000)
    LLM_TEMPERATURE: float = Field(0.3, ge=0.0, le=2.0)

    # ── CORS ──
    CORS_ORIGINS: list[str] = Field(
        default=["*"],
        description="允许跨域的来源，生产环境必须指定具体域名",
    )

    # ── 认证 ──
    AUTH_ENABLED: bool = Field(True, description="是否开启 API Key 认证")
    API_KEY: str = Field(
        ..., description="API Key，用于请求认证。开发环境可设为任意值"
    )

    # ── 关闭 ──
    SHUTDOWN_TIMEOUT: int = Field(10, ge=1, le=60, description="优雅关闭最长等待秒数")

    # ── 限流 ──
    RATE_LIMIT_ENABLED: bool = Field(True)
    RATE_LIMIT_PER_MINUTE: int = Field(30, ge=1, description="每分钟每 IP 最大请求数")

    # ── 检索优化 ──
    EMBEDDING_CACHE_SIZE: int = Field(256, ge=0, le=10000, description="查询 Embedding LRU 缓存大小，0 禁用")
    RETRIEVAL_TOP_K: int = Field(20, ge=5, le=100, description="检索召回数量")
    HYBRID_SEARCH_TIMEOUT: float = Field(5.0, ge=1.0, le=30.0, description="混合检索超时秒数")

    # ── Tool Calling ──
    TOOL_CALLING_MAX_ITERATIONS: int = Field(5, ge=1, le=20, description="Function Calling 最大迭代次数")

    # ── JWT 认证 ──
    JWT_SECRET_KEY: str = Field(..., min_length=32, description="JWT 签名密钥，至少32字符")
    JWT_ALGORITHM: str = Field("HS256", description="JWT 签名算法")
    JWT_EXPIRE_MINUTES: int = Field(60, ge=1, description="Access Token 过期时间(分钟)")
    JWT_REFRESH_EXPIRE_DAYS: int = Field(7, ge=1, description="Refresh Token 过期时间(天)")

    # ── 多租户 ──
    MULTI_TENANT_ENABLED: bool = Field(True, description="是否启用多租户数据隔离")

    # ── 校验 ──
    @field_validator("DATABASE_URL", mode="after")
    @classmethod
    def _check_db_url(cls, v: str) -> str:
        if "asyncpg" not in v:
            raise ValueError("DATABASE_URL 必须使用 asyncpg 驱动: postgresql+asyncpg://...")
        return v

    @field_validator("DASHSCOPE_API_KEY", mode="before")
    @classmethod
    def _check_dashscope_api_key(cls, v: object) -> object:
        """确保 DashScope API Key 非空，友好提示。"""
        raw = v if isinstance(v, str) else str(v) if v else ""
        if not raw or raw.strip() == "":
            raise ValueError(
                "DASHSCOPE_API_KEY 未设置。请在 .env 文件中配置: DASHSCOPE_API_KEY=sk-xxx"
            )
        return raw

    @field_validator("API_KEY", mode="before")
    @classmethod
    def _check_api_key(cls, v: object) -> object:
        """确保 API Key 非空。"""
        raw = v if isinstance(v, str) else str(v) if v else ""
        if not raw or raw.strip() == "":
            raise ValueError(
                "API_KEY 未设置。请在 .env 文件中配置: API_KEY=your-secret-key"
            )
        return raw

    @field_validator("DEBUG", mode="after")
    @classmethod
    def _warn_prod_debug(cls, v: bool, info) -> bool:
        env = info.data.get("ENV", "dev")
        if env == "prod" and v:
            raise ValueError("生产环境(ENV=prod) 不能开启 DEBUG=True")
        return v

    @field_validator("CORS_ORIGINS", mode="after")
    @classmethod
    def _warn_cors(cls, v: list[str], info) -> list[str]:
        env = info.data.get("ENV", "dev")
        if env == "prod" and "*" in v:
            raise ValueError("生产环境(ENV=prod) CORS_ORIGINS 不能为 ['*']，请指定具体域名")
        return v

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }


settings = Settings()
