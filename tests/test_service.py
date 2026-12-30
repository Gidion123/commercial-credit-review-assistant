"""Exercise the public API at the HTTP boundary with an isolated client per test."""

import pytest
from httpx import ASGITransport, AsyncClient

from credit_review import service
from credit_review.api import app

pytestmark = pytest.mark.anyio


@pytest.fixture
def anyio_backend():
    """Use the same event loop backend as the local Uvicorn demo."""
    return "asyncio"


@pytest.fixture
async def client():
    """Send HTTP requests through the middleware without binding a network port."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as session:
        yield session


async def send(client, **changes):
    """Start with a valid ND-1 selection and override the fields under test."""
    payload = {"case": "A", "facility": "ND-1", **changes}
    return await client.post("/api/analyze", json=payload)


async def test_api(client):
    assert (await client.get("/health")).status_code == 200
    assert (await client.get("/ready")).json()["packets"] == 3
    assert (await client.get("/docs")).status_code == 200
    assert (await send(client, bp=50)).json()["result"]["stress"] == "shortfall"
    lake = await send(client, case="B", facility="MP-2")
    assert lake.json()["result"]["action"] == "continue"
    subsidiary = await send(client, case="C", facility="SC-1")
    assert subsidiary.json()["result"]["actual"] is None
    assert (await send(client, mode="outage_drill")).json()["fallback"]
    assert (await send(client)).json()["fallback"] is None


@pytest.mark.parametrize(
    "bad",
    [
        dict(case="Z"),
        dict(facility="SC-1"),
        dict(bp=101),
        dict(bp=False),
        dict(bp=0.0),
        dict(bp=50.0),
        dict(bp="50"),
        dict(url="https://example.org"),
        dict(mode="live"),
        dict(case="C", facility="SC-1", bp=50),
    ],
)
async def test_invalid(client, bad):
    assert (await send(client, **bad)).status_code == 422


@pytest.mark.parametrize("bp", (0, 25, 48, 50, 75, 100))
async def test_supported_shocks(client, bp):
    response = await send(client, bp=bp)
    assert response.status_code == 200
    assert response.json()["request"]["bp"] == bp


async def test_whole_basis_point_range(client):
    """Every step changes interest, while the current contractual finding stays fixed."""
    from decimal import Decimal

    assert (await send(client, bp=-1)).status_code == 422
    for bp in range(101):
        result = (await send(client, bp=bp)).json()["result"]
        assert result["action"] == "continue"
        assert Decimal(result["extra"]) == bp
        assert Decimal(result["rate"]) == 9 + Decimal(bp) / 100
        assert Decimal(result["projected_cash_margin"]) == 60 - Decimal("1.25") * bp
        assert result["stress"] == ("within" if bp <= 48 else "shortfall")


async def test_unavailable(client, monkeypatch, tmp_path):
    monkeypatch.setattr(service, "DATA", tmp_path / "absent")
    assert (await client.get("/ready")).status_code == 503
    assert (await send(client)).status_code == 503
    assert (await client.get("/health")).status_code == 200


async def test_size(client):
    assert (await send(client, text="x" * 1100)).status_code == 413
