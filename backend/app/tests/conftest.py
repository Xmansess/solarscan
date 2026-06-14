from __future__ import annotations

import asyncio

import asyncpg
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

import app.models  # noqa: F401  (registers all models)
from app.core.config import settings
from app.core.db import get_db
from app.main import app
from app.models import Base

TEST_URL = settings.effective_test_database_url
_URL = make_url(TEST_URL)
_DB_NAME = _URL.database
_ALL_TABLES = [t.name for t in Base.metadata.sorted_tables]


async def _prepare_database() -> None:
    # 1. Create the test database if it does not yet exist.
    conn = await asyncpg.connect(
        host=_URL.host,
        port=_URL.port or 5432,
        user=_URL.username,
        password=_URL.password,
        database="postgres",
    )
    try:
        exists = await conn.fetchval(
            "SELECT 1 FROM pg_database WHERE datname = $1", _DB_NAME
        )
        if not exists:
            await conn.execute(f'CREATE DATABASE "{_DB_NAME}"')
    finally:
        await conn.close()

    # 2. Enable PostGIS and (re)create a clean schema from the models.
    engine = create_async_engine(TEST_URL, poolclass=NullPool)
    async with engine.begin() as c:
        await c.execute(text("CREATE EXTENSION IF NOT EXISTS postgis"))
        await c.run_sync(Base.metadata.drop_all)
        await c.run_sync(Base.metadata.create_all)
    await engine.dispose()


@pytest.fixture(scope="session", autouse=True)
def _setup_database():
    asyncio.run(_prepare_database())
    yield


@pytest_asyncio.fixture
async def db_engine():
    engine = create_async_engine(TEST_URL, poolclass=NullPool)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture
async def db_session(db_engine) -> AsyncSession:
    maker = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as session:
        yield session


@pytest_asyncio.fixture
async def client(db_engine):
    maker = async_sessionmaker(db_engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_get_db():
        async with maker() as session:
            try:
                yield session
            except Exception:
                await session.rollback()
                raise

    app.dependency_overrides[get_db] = _override_get_db
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    app.dependency_overrides.clear()

    # Reset state between tests.
    async with db_engine.begin() as conn:
        await conn.execute(
            text(f'TRUNCATE TABLE {", ".join(_ALL_TABLES)} RESTART IDENTITY CASCADE')
        )


@pytest_asyncio.fixture
async def auth_headers(client):
    async def _make(role: str = "admin", email: str | None = None) -> dict[str, str]:
        email = email or f"{role}@example.com"
        resp = await client.post(
            "/api/auth/dev-login", json={"email": email, "role": role}
        )
        assert resp.status_code == 200, resp.text
        return {"Authorization": f"Bearer {resp.json()['access_token']}"}

    return _make
