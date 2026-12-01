import json
from dataclasses import replace

import httpx
import pytest
from fastapi.testclient import TestClient
from openai import OpenAI
from sqlalchemy import select

from app.main import create_app
from app.models import UsageLog
from conftest import account


def completion(content):
    return {
        "id": "mock-completion",
        "created": 1,
        "model": "openai/gpt-oss-120b",
        "object": "chat.completion",
        "choices": [{
            "index": 0, "finish_reason": "stop",
            "message": {"role": "assistant", "content": content},
        }],
        "usage": {"prompt_tokens": 100, "completion_tokens": 25, "total_tokens": 125},
    }


@pytest.mark.parametrize(
    "output,status_code,log_status",
    [
        (["ml-leakage"], 201, "answered"),
        (["fabricated-id"], 502, "invalid_output"),
        ({"status": "insufficient_context", "answer": "", "source_ids": []}, 201, "insufficient_context"),
        ("not JSON", 502, "invalid_output"),
        (429, 503, "rate_limited"),
        (500, 502, "provider_error"),
        ("timeout", 504, "timeout"),
    ],
)
def test_groq_http_contract(config, output, status_code, log_status):
    live = replace(config, mode="groq", groq_key="fake-test-only", input_rate=0.33, output_rate=0.71)

    def mocked_provider(request):
        assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
        payload = json.loads(request.content)
        assert payload["model"] == "openai/gpt-oss-120b"
        assert payload["response_format"]["type"] == "json_schema"
        context = json.loads(payload["messages"][1]["content"])
        assert [source["id"] for source in context["passages"]] == ["ml-leakage"]
        if output == "timeout":
            raise httpx.ReadTimeout("Simulated timeout", request=request)
        if isinstance(output, int):
            return httpx.Response(output, json={"error": {"message": "internal provider details"}})
        if isinstance(output, list):
            text = json.dumps({
                "status": "answered", "answer": "Fit scalers only on training data.", "source_ids": output,
            })
        else:
            text = json.dumps(output) if isinstance(output, dict) else output
        return httpx.Response(200, json=completion(text))

    app = create_app(live)
    with TestClient(app) as client:
        provider = app.state.rag.answerer
        provider.close()
        provider.client = OpenAI(
            api_key=live.groq_key, base_url=live.groq_base_url, max_retries=0,
            http_client=httpx.Client(transport=httpx.MockTransport(mocked_provider)),
        )
        auth = account(client)
        result = client.post("/api/v1/chat/ask", json={"question": "What is data leakage?"}, headers=auth)
        assert result.status_code == status_code
        history = client.get("/api/v1/chat/history", headers=auth).json()
        assert len(history) == (1 if status_code == 201 else 0)
        if log_status == "answered":
            assert result.json()["sources"][0]["id"] == "ml-leakage"
        if log_status == "insufficient_context":
            assert result.json()["sources"] == []
        assert "internal provider details" not in result.text
        with app.state.sessions() as db:
            usage = db.scalars(select(UsageLog)).one()
            assert usage.status == log_status
            if output not in (429, 500, "timeout"):
                assert usage.input_tokens == 100 and usage.output_tokens == 25
                assert usage.estimated_cost_usd == pytest.approx(0.00005075)
            else:
                assert usage.estimated_cost_usd is None


def test_missing_key_returns_helpful_error(config):
    with TestClient(create_app(replace(config, mode="groq"))) as client:
        auth = account(client)
        known = client.post("/api/v1/chat/ask", json={"question": "What is data leakage?"}, headers=auth)
        assert known.status_code == 503
        assert "GROQ_API_KEY" in known.json()["detail"]
        unknown = client.post("/api/v1/chat/ask", json={"question": "What is the capital of Jupiter?"}, headers=auth)
        assert unknown.json()["status"] == "insufficient_context"
