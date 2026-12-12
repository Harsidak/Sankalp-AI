import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import event
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.core import rate_limit
from app.core.database import Base, get_db
from app.main import app

engine = create_async_engine("sqlite+aiosqlite:///:memory:")


@event.listens_for(engine.sync_engine, "connect")
def enable_foreign_keys(dbapi_connection, _):
    # SQLite ignores foreign keys unless asked, which would let the cascade tests pass for the wrong reason.
    cursor = dbapi_connection.cursor()
    cursor.execute("PRAGMA foreign_keys=ON")
    cursor.close()


@pytest.fixture(autouse=True)
def reset_rate_limit():
    rate_limit.attempts.clear()


@pytest.fixture
async def db_session():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    async with async_sessionmaker(engine, expire_on_commit=False)() as session:
        yield session
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


@pytest.fixture
async def client(db_session):
    async def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()


@pytest.fixture
async def auth_headers(client) -> dict[str, str]:
    response = await client.post(
        "/api/v1/auth/register",
        json={"email": "api@test.dev", "password": "TestPass123", "full_name": "Api User"},
    )
    return {"Authorization": f"Bearer {response.json()['data']['access_token']}"}
