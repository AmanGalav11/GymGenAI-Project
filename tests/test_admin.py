import pytest
from httpx import AsyncClient
from app.core.security import create_access_token

pytestmark = pytest.mark.asyncio


def admin_headers():
    token = create_access_token(subject="admin-test-id", role="ADMIN")
    return {"Authorization": f"Bearer {token}"}


async def test_list_members(client: AsyncClient):
    r = await client.get("/admin/members", headers=admin_headers())
    assert r.status_code == 200
    data = r.json()
    assert "total" in data
    assert "items" in data


async def test_analytics_summary(client: AsyncClient):
    r = await client.get("/admin/analytics/summary", headers=admin_headers())
    assert r.status_code == 200
    data = r.json()
    assert "total_members" in data
    assert "active_trials" in data


async def test_create_plan(client: AsyncClient):
    r = await client.post("/admin/plans", headers=admin_headers(), json={
        "name": "Test Plan",
        "description": "A test plan",
        "price_cents": 500,
        "currency": "USD",
        "billing_period": "monthly",
        "is_active": True,
    })
    assert r.status_code == 201
    assert r.json()["name"] == "Test Plan"


async def test_list_plans(client: AsyncClient):
    r = await client.get("/admin/plans", headers=admin_headers())
    assert r.status_code == 200
    assert isinstance(r.json(), list)


async def test_create_offer(client: AsyncClient):
    r = await client.post("/admin/offers", headers=admin_headers(), json={
        "title": "Summer Sale",
        "description": "50% off",
        "starts_at": "2024-06-01T00:00:00Z",
        "ends_at": "2024-06-30T23:59:59Z",
        "is_active": True,
    })
    assert r.status_code == 201
    assert r.json()["title"] == "Summer Sale"


async def test_admin_forbidden_for_member(client: AsyncClient, auth_headers):
    r = await client.get("/admin/members", headers=auth_headers)
    assert r.status_code == 403
