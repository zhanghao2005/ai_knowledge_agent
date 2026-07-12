"""
向量化模块 — 通过 DashScope (阿里云) 将文本转为向量。

使用 OpenAI 兼容接口，只需改 base_url 和 api_key。
"""
import asyncio
import logging

from openai import AsyncOpenAI

from app.core.config import settings

logger = logging.getLogger(__name__)

_client: AsyncOpenAI | None = None


def _get_client() -> AsyncOpenAI:
    """懒加载 OpenAI 客户端（指向 DashScope）"""
    global _client
    if _client is None:
        _client = AsyncOpenAI(
            api_key=settings.DASHSCOPE_API_KEY,
            base_url=settings.DASHSCOPE_BASE_URL,
        )
    return _client


async def embed_texts(texts: list[str]) -> list[list[float]]:
    """
    批量将文本转为向量。

    返回与 texts 等长的向量列表，每个向量为 1024 维。
    """
    if not texts:
        return []

    client = _get_client()
    logger.info("开始向量化 | count=%d | model=%s", len(texts), settings.EMBEDDING_MODEL)

    # DashScope text-embedding-v3 单次最多 6 条，分段调用
    batch_size = 6
    all_embeddings: list[list[float]] = []

    # dimensions 参数仅 text-embedding-v3/v4 支持，v1/v2 不支持
    model = settings.EMBEDDING_MODEL
    extra = {}
    if any(v in model for v in ("v3", "v4")):
        extra["dimensions"] = settings.EMBEDDING_DIM

    for i in range(0, len(texts), batch_size):
        batch = texts[i : i + batch_size]
        resp = await client.embeddings.create(
            model=model,
            input=batch,
            **extra,
        )
        all_embeddings.extend([d.embedding for d in resp.data])

    logger.info("向量化完成 | count=%d", len(all_embeddings))
    return all_embeddings


async def embed_single(text: str) -> list[float]:
    """单条文本向量化"""
    results = await embed_texts([text])
    return results[0]
