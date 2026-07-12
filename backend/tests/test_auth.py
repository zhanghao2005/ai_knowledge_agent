"""认证中间件测试。"""
from fastapi.testclient import TestClient


def test_no_api_key_returns_401(client: TestClient):
    response = client.get("/api/v1/conversations")
    assert response.status_code == 401
    data = response.json()
    assert data["code"] == 401
    assert "API Key" in data["message"]


def test_wrong_api_key_returns_401(client: TestClient):
    response = client.get(
        "/api/v1/conversations",
        headers={"X-API-Key": "wrong-key"},
    )
    assert response.status_code == 401


def test_correct_api_key_returns_200(client: TestClient, auth_headers: dict):
    response = client.get("/api/v1/conversations", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0


def test_bearer_token_auth_works(client: TestClient, api_key: str):
    response = client.get(
        "/api/v1/conversations",
        headers={"Authorization": f"Bearer {api_key}"},
    )
    assert response.status_code == 200


def test_health_endpoints_skip_auth(client: TestClient):
    """健康检查端点不需要认证"""
    response = client.get("/health")
    assert response.status_code == 200
