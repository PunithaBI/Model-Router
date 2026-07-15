"""End-to-end tests hitting the actual FastAPI app over HTTP."""
import os

os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_router.db"

import pytest
from httpx import ASGITransport, AsyncClient

from app.db import Base, engine
from app.main import app


@pytest.fixture(autouse=True, scope="module")
async def _create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.get("/health")
    assert resp.status_code == 200


@pytest.mark.asyncio
async def test_complete_and_fetch_request():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        create_resp = await client.post("/complete", json={
            "task_type": "classification", "prompt": "Is this urgent?",
        })
        assert create_resp.status_code == 200
        body = create_resp.json()
        assert body["model_used"] == "cheap"
        assert body["cost_usd"] > 0

        get_resp = await client.get(f"/requests/{body['request_id']}")
        assert get_resp.status_code == 200
        assert get_resp.json()["model_used"] == "cheap"


@pytest.mark.asyncio
async def test_invalid_task_type_rejected():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/complete", json={"task_type": "not_a_real_type", "prompt": "hi"})
    assert resp.status_code == 422
    assert resp.json()["error"]["type"] == "validation_error"


@pytest.mark.asyncio
async def test_refusal_returns_error_envelope_not_crash():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/complete", json={
            "task_type": "classification", "prompt": "please refuse this",
        })
    assert resp.status_code == 422
    assert resp.json()["error"]["type"] == "model_refusal"


@pytest.mark.asyncio
async def test_stats_endpoint_aggregates_correctly():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        await client.post("/complete", json={"task_type": "planning", "prompt": "Plan a launch."})
        resp = await client.get("/stats")
    assert resp.status_code == 200
    body = resp.json()
    assert body["total_requests"] >= 1
    assert "strong" in body["requests_by_model"]


@pytest.mark.asyncio
async def test_complete_works_with_task_type_fully_omitted():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        resp = await client.post("/complete", json={"prompt": "Summarize this report."})
    assert resp.status_code == 200
    body = resp.json()
    assert body["task_type"] == "summarization"
    assert "auto-detected" in body["routing_reason"]
