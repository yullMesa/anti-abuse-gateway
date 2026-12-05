from collections.abc import AsyncGenerator

import pytest
from httpx import ASGITransport, AsyncClient

from app.infra.audit import audit_log
from app.infra.store import memory_store
from app.main import app


@pytest.fixture(autouse=True)
async def clean_state() -> AsyncGenerator[None, None]:
    await memory_store.clear_all()
    await audit_log.clear()
    yield
    await memory_store.clear_all()
    await audit_log.clear()


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://testserver") as ac:
        yield ac