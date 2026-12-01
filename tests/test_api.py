from fastapi.testclient import TestClient

from app.main import create_app
from conftest import account

ASK = "/api/v1/chat/ask"
HISTORY = "/api/v1/chat/history"
ME = "/api/v1/users/me"
REGISTER = "/api/v1/auth/register"
LOGIN = "/api/v1/auth/login"
QUESTION = {"question": "What is data leakage?"}


def test_health_and_openapi(client):
    assert client.get("/health").json() == {
        "status": "ok", "database": "ok", "mode": "demo", "groq_configured": False,
    }
    assert client.get("/docs").status_code == 200
    assert len(client.get("/openapi.json").json()["paths"]) == 7


def test_auth_validation(client):
    assert client.get(ME).status_code == 401
    assert client.post(ASK, json=QUESTION).status_code == 401
    assert client.get(ME, headers={"Authorization": "Bearer invalid"}).status_code == 401
    auth = account(client, "student@example.com")
    assert client.get(ME, headers=auth).json()["email"] == "student@example.com"
    credentials = {"email": "STUDENT@example.com", "password": "a-unique-long-test-string"}
    assert client.post(REGISTER, json=credentials).status_code == 409
    assert client.post(LOGIN, json=credentials).status_code == 401
    invalid = client.post(REGISTER, json={"email": "invalid", "password": "short-secret"})
    assert invalid.status_code == 422
    assert "short-secret" not in invalid.text


def test_answer_and_private_history(client):
    first, second = account(client), account(client)
    response = client.post(ASK, json=QUESTION, headers=first)
    assert response.status_code == 201
    item = response.json()
    assert item["status"] == "answered" and item["mode"] == "demo"
    assert item["sources"][0]["id"] == "ml-leakage"
    assert item["answer"] == item["sources"][0]["excerpt"]
    assert client.get(HISTORY, headers=first).json() == [item]
    assert client.get(HISTORY, headers=second).json() == []
    item_url = f"{HISTORY}/{item['id']}"
    assert client.delete(item_url, headers=second).status_code == 404
    assert client.delete(item_url, headers=first).status_code == 204
    assert client.delete(item_url, headers=first).status_code == 404
    assert client.get(HISTORY, headers=first).json() == []


def test_insufficient_context(client):
    auth = account(client)
    response = client.post(ASK, json={"question": "What is the capital of Jupiter?"}, headers=auth)
    assert response.status_code == 201
    assert response.json()["status"] == "insufficient_context"
    assert response.json()["sources"] == []
    assert client.post(ASK, json={"question": "  "}, headers=auth).status_code == 422


def test_history_survives_application_restart(config):
    with TestClient(create_app(config)) as first:
        auth = account(first)
        item = first.post(ASK, json=QUESTION, headers=auth).json()
    with TestClient(create_app(config)) as restarted:
        assert restarted.get(HISTORY, headers=auth).json() == [item]
