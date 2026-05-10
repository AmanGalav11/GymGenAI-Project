import pytest
from httpx import AsyncClient

pytestmark = pytest.mark.asyncio

SIGNUP_PAYLOAD = {
    "email": "auth_test@example.com",
    "password": "Auth@1234",
    "name": "Auth Tester",
    "gender": "female",
    "dob": "1998-03-20",
    "height_cm": 162,
    "weight_kg": 58,
    "activity_level": "light",
    "goal": "loss",
    "dietary_prefs": "veg",
    "allergies": ["gluten"],
}


async def test_signup(client: AsyncClient):
    r = await client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    assert r.status_code == 201
    assert "access_token" in r.json()


async def test_signup_duplicate(client: AsyncClient):
    await client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    r = await client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    assert r.status_code == 400


async def test_login(client: AsyncClient):
    await client.post("/auth/signup", json=SIGNUP_PAYLOAD)
    r = await client.post("/auth/login", json={"email": SIGNUP_PAYLOAD["email"], "password": SIGNUP_PAYLOAD["password"]})
    assert r.status_code == 200
    assert "access_token" in r.json()


async def test_login_wrong_password(client: AsyncClient):
    r = await client.post("/auth/login", json={"email": SIGNUP_PAYLOAD["email"], "password": "wrongpass"})
    assert r.status_code == 401


async def test_me(client: AsyncClient, auth_headers):
    r = await client.get("/auth/me", headers=auth_headers)
    assert r.status_code == 200
    data = r.json()
    assert "email" in data
    assert data["role"] == "MEMBER"


async def test_me_no_token(client: AsyncClient):
    r = await client.get("/auth/me")
    assert r.status_code == 403
