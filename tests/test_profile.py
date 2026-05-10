import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_get_profile(client: AsyncClient, auth_headers):
    r = await client.get("/profile", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "user_id" in data


async def test_update_profile(client: AsyncClient, auth_headers):
    r = await client.put("/profile", headers=auth_headers, json={
        "weight_kg": 80,
        "goal": "gain",
        "activity_level": "very_active",
    })
    assert r.status_code == 200
    assert r.json()["weight_kg"] == 80


async def test_profile_unauthorized(client: AsyncClient):
    r = await client.get("/profile")
    assert r.status_code == 403
