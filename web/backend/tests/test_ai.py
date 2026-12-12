import json

from app.config import settings
from app.schemas.ai import ChatTurn
from app.services import ai_service


def test_messages_put_history_between_the_system_prompt_and_the_new_turn():
    history = [ChatTurn(role="user", content="hi"), ChatTurn(role="assistant", content="hello")]

    messages = ai_service.build_messages("how are you?", history)

    assert [m["role"] for m in messages] == ["system", "user", "assistant", "user"]
    assert messages[-1]["content"] == "how are you?"


async def test_stream_reports_a_missing_api_key_as_an_error_event(client, auth_headers, monkeypatch):
    monkeypatch.setattr(settings, "llm_api_key", None)

    response = await client.post("/api/v1/ai/stream", json={"prompt": "hi"}, headers=auth_headers)

    data_lines = [line for line in response.text.splitlines() if line.startswith("data:")]
    assert "LLM_API_KEY" in json.loads(data_lines[0][5:])["error"]


async def test_stream_requires_authentication(client):
    assert (await client.post("/api/v1/ai/stream", json={"prompt": "hi"})).status_code == 401
