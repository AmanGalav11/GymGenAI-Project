import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio


async def test_search_foods(client: AsyncClient, auth_headers):
    r = await client.get("/foods?query=chicken", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


async def test_get_targets_empty(client: AsyncClient, auth_headers):
    r = await client.get("/targets", headers=auth_headers)
    assert r.status_code == 200


async def test_add_meal(client: AsyncClient, auth_headers):
    r = await client.post("/meals", headers=auth_headers, json={
        "meal_type": "breakfast",
        "servings": 1.5,
        "logged_at": "2024-06-01T08:00:00Z",
    })
    assert r.status_code == 201
    data = r.json()
    assert data["meal_type"] == "breakfast"
    return data["id"]


async def test_get_meals(client: AsyncClient, auth_headers):
    r = await client.get("/meals?date=2024-06-01", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)


async def test_delete_meal(client: AsyncClient, auth_headers):
    add = await client.post("/meals", headers=auth_headers, json={
        "meal_type": "snack",
        "servings": 1,
        "logged_at": "2024-06-01T15:00:00Z",
    })
    meal_id = add.json()["id"]
    r = await client.delete(f"/meals/{meal_id}", headers=auth_headers)
    assert r.status_code == 204


async def test_create_note(client: AsyncClient, auth_headers):
    r = await client.post("/notes", headers=auth_headers, json={
        "date": "2024-06-01",
        "text": "Felt great today",
        "mood": "happy",
        "energy": 8,
        "sleep_hours": 7.5,
    })
    assert r.status_code == 201
    assert r.json()["mood"] == "happy"


async def test_get_notes(client: AsyncClient, auth_headers):
    r = await client.get("/notes", headers=auth_headers)
    assert r.status_code == 200
    assert isinstance(r.json(), list)
