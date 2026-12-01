from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def config(tmp_path):
    return Settings(
        database_url=f"sqlite:///{tmp_path / 'test.db'}", jwt_secret="z" * 48,
        mode="demo", groq_key="", groq_model="openai/gpt-oss-120b",
        groq_base_url="https://api.groq.com/openai/v1",
    )


@pytest.fixture
def client(config):
    with TestClient(create_app(config)) as test_client:
        yield test_client


def account(client, email=None):
    credentials = {
        "email": email or f"{uuid4().hex}@example.com",
        "password": "a long test passphrase",
    }
    assert client.post("/api/v1/auth/register", json=credentials).status_code == 201
    response = client.post("/api/v1/auth/login", json=credentials)
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}
