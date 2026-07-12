"""
测试 fixtures — 使用 FastAPI TestClient，避免 ASGI lifespan 重复启动问题。
"""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from app.main import app
from app.core.config import settings

TEST_API_KEY = settings.API_KEY


@pytest.fixture(scope="session")
def api_key() -> str:
    return TEST_API_KEY


@pytest.fixture(scope="session")
def auth_headers(api_key: str) -> dict[str, str]:
    return {"X-API-Key": api_key}


@pytest.fixture(scope="session")
def client() -> TestClient:
    """FastAPI 官方 TestClient — 整个测试会话复用一个实例"""
    with TestClient(app, base_url="http://test") as c:
        yield c
