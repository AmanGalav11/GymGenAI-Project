import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_get_membership(client: AsyncClient, auth_headers):
    r = await client.get("/membership", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert data["status"] == "trial"
    assert data["is_trial_active"] is True


async def test_cancel_membership(client: AsyncClient, auth_headers):
    r = await client.post("/membership/cancel", headers=auth_headers)
    assert r.status_code == 200
    assert r.json()["message"] == "Membership canceled"


async def test_upgrade_invalid_plan(client: AsyncClient, auth_headers):
    r = await client.post("/membership/upgrade", headers=auth_headers, json={"plan_id": "nonexistent"})
    assert r.status_code == 404


async def test_membership_unauthorized(client: AsyncClient):
    r = await client.get("/membership")
    assert r.status_code == 403
