"""Test: decision submission returns 202 with trace_id."""

import pytest

@pytest.mark.asyncio
async def test_create_decision(client):
    payload = {"problem": "Should we expand into a new market this quarter?"}
    resp = await client.post("/api/v1/decisions/", json=payload)
    assert resp.status_code == 202
    data = resp.json()
    assert "trace_id" in data
    assert data["status"] == "processing"
