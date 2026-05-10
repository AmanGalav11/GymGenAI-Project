import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_chat_message(client: AsyncClient, auth_headers):
    r = await client.post("/chat/message", headers=auth_headers, json={
        "content": "What should I eat for breakfast to lose weight?"
    })
    assert r.status_code == 200
    data = r.json()
    assert "session_id" in data
    assert "content" in data
    assert len(data["content"]) > 0


async def test_chat_with_session(client: AsyncClient, auth_headers):
    # First message — creates session
    r1 = await client.post("/chat/message", headers=auth_headers, json={
        "content": "How much protein do I need?"
    })
    session_id = r1.json()["session_id"]

    # Second message — continues session
    r2 = await client.post("/chat/message", headers=auth_headers, json={
        "session_id": session_id,
        "content": "Give me a high protein meal plan."
    })
    assert r2.status_code == 200
    assert r2.json()["session_id"] == session_id


async def test_chat_unauthorized(client: AsyncClient):
    r = await client.post("/chat/message", json={"content": "Hello"})
    assert r.status_code == 403
