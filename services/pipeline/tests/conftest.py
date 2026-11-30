"""Integration tests run against a real PostgreSQL (migrated by Liquibase) and the in-memory graph.

Needs: DB_* pointing at a migrated database, DATA_DIR with Enron mailboxes, MAILPARSE_BIN built.
"""

import os
import uuid

import pytest
from httpx import ASGITransport, AsyncClient

os.environ.setdefault("JWT_SECRET", "test-secret-that-is-long-enough-for-hs256-ok")

from src import database  # noqa: E402
from src.events import client as events  # noqa: E402
from src.graph.dependencies import get_graph  # noqa: E402
from src.main import create_app  # noqa: E402
from tests.fakes.memory_graph import MemoryGraphRepository  # noqa: E402

GRAPH = MemoryGraphRepository()


@pytest.fixture(scope="session")
async def app():
    await database.open_pool()
    application = create_app(use_lifespan=False)
    application.dependency_overrides[get_graph] = lambda: GRAPH
    yield application
    await database.close_pool()


@pytest.fixture(scope="session")
async def client(app):
    async def no_signal(case_id, event):
        return True
    events.signal = no_signal
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:
        yield c


@pytest.fixture(scope="session")
async def token(client):
    r = await client.post("/api/v1/auth/login", json={"username": "manager", "password": "Passw0rd!"})
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture(scope="session")
async def case_id(app):
    cid = str(uuid.uuid4())
    async with database.pool().connection() as conn:
        await conn.execute("insert into app.cases (id, name, legal_basis_ref, created_by) values (%s,%s,%s,%s)",
                           (cid, "Test case", "TEST-1", "manager"))
    yield cid
    async with database.pool().connection() as conn:
        await conn.execute("delete from app.cases where id = %s", (cid,))
