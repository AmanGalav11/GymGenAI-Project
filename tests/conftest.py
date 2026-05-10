import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test_gymgenai.db")
os.environ.setdefault("JWT_SECRET", "test_secret_32_chars_long_enough!")
os.environ.setdefault("JWT_EXP_MIN", "60")
os.environ.setdefault("APP_ENV", "dev")
os.environ.setdefault("AZURE_OPENAI_ENDPOINT", "")
os.environ.setdefault("AZURE_OPENAI_API_KEY", "")
os.environ.setdefault("AZURE_OPENAI_DEPLOYMENT", "gpt-4o")
os.environ.setdefault("PAYMENT_PROVIDER", "none")
os.environ.setdefault("STRIPE_SECRET_KEY", "")
os.environ.setdefault("STRIPE_WEBHOOK_SECRET", "")
os.environ.setdefault("RAZORPAY_KEY_ID", "")
os.environ.setdefault("RAZORPAY_KEY_SECRET", "")
os.environ.setdefault("APP_INSIGHTS_CONNECTION_STRING", "")
os.environ.setdefault("KEY_VAULT_URI", "")

from app.main import app
from app.db.session import Base, get_db

TEST_DB_URL = "sqlite+aiosqlite:///./test_gymgenai.db"
test_engine = create_async_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = async_sessionmaker(test_engine, expire_on_commit=False)


async def override_get_db():
    async with TestSession() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_db():
    import app.models  # noqa
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await test_engine.dispose()
    if os.path.exists("./test_gymgenai.db"):
        os.remove("./test_gymgenai.db")


@pytest_asyncio.fixture
async def client():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def auth_headers(client: AsyncClient):
    """Register + login a test member, return auth headers."""
    payload = {
        "email": "testuser@example.com",
        "password": "Test@1234",
        "name": "Test User",
        "gender": "male",
        "dob": "1995-06-15",
        "height_cm": 175,
        "weight_kg": 75,
        "activity_level": "moderate",
        "goal": "maintain",
        "dietary_prefs": "non-veg",
        "allergies": [],
    }
    r = await client.post("/auth/signup", json=payload)
    if r.status_code == 400:  # already exists
        r = await client.post("/auth/login", json={"email": payload["email"], "password": payload["password"]})
    token = r.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
