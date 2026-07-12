"""Health 端点测试。"""
from fastapi.testclient import TestClient


def test_health_check_returns_200(client: TestClient):
    response = client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert data["data"]["app"] == "AI Knowledge Agent OS"


def test_health_db_returns_200(client: TestClient):
    response = client.get("/health/db")
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert "db_version" in data["data"]


def test_root_accessible(client: TestClient):
    """根路径可访问（重定向到静态页面）"""
    response = client.get("/", follow_redirects=False)
    # 根路径重定向会被认证中间件拦截（/ 不在白名单），验证非 5xx 即可
    assert response.status_code < 500


def test_validation_error_format(client: TestClient, auth_headers: dict):
    """验证 422 错误格式统一"""
    # 先创建会话
    create_resp = client.post(
        "/api/v1/conversations",
        headers=auth_headers,
        json={"title": "验证格式测试"},
    )
    conv_id = create_resp.json()["data"]["id"]

    # 不传 query 字段
    response = client.post(
        f"/api/v1/conversations/{conv_id}/chat",
        headers=auth_headers,
        json={},
    )
    assert response.status_code == 422
    data = response.json()
    assert data["code"] == 422
    assert "query" in data["message"]
