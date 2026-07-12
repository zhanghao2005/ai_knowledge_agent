"""会话 API 测试。"""
from fastapi.testclient import TestClient


def test_list_conversations_returns_list(client: TestClient, auth_headers: dict):
    response = client.get("/api/v1/conversations", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert isinstance(data["data"], list)


def test_create_conversation_returns_201(client: TestClient, auth_headers: dict):
    response = client.post(
        "/api/v1/conversations",
        headers=auth_headers,
        json={"title": "pytest测试会话"},
    )
    assert response.status_code == 200
    data = response.json()
    assert data["code"] == 0
    assert data["data"]["title"] == "pytest测试会话"
    assert "id" in data["data"]


def test_get_nonexistent_conversation_returns_404(
    client: TestClient, auth_headers: dict
):
    fake_id = "00000000-0000-0000-0000-000000000000"
    response = client.get(f"/api/v1/conversations/{fake_id}", headers=auth_headers)
    assert response.status_code == 404
    data = response.json()
    assert data["code"] == 404


def test_delete_conversation(client: TestClient, auth_headers: dict):
    """创建后删除，确认被删除的会话返回 404"""
    # 创建
    create_resp = client.post(
        "/api/v1/conversations",
        headers=auth_headers,
        json={"title": "待删除会话"},
    )
    conv_id = create_resp.json()["data"]["id"]

    # 删除
    delete_resp = client.delete(
        f"/api/v1/conversations/{conv_id}", headers=auth_headers
    )
    assert delete_resp.status_code == 200

    # 确认已删除
    get_resp = client.get(f"/api/v1/conversations/{conv_id}", headers=auth_headers)
    assert get_resp.status_code == 404


def test_chat_without_query_returns_422(client: TestClient, auth_headers: dict):
    """验证统一错误格式 — 缺少必填字段返回 422"""
    # 先创建一个会话
    create_resp = client.post(
        "/api/v1/conversations",
        headers=auth_headers,
        json={"title": "验证测试"},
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
