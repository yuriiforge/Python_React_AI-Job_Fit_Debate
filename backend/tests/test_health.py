import pytest
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import AsyncEngine

from app import db


def test_health_returns_ok(client: TestClient) -> None:
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_ready_when_database_answers(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def ping(_: AsyncEngine) -> None:
        return None

    monkeypatch.setattr(db, "ping", ping)

    response = client.get("/api/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_not_ready_when_database_fails(client: TestClient, monkeypatch: pytest.MonkeyPatch) -> None:
    async def ping(_: AsyncEngine) -> None:
        raise ConnectionRefusedError("secret-host")

    monkeypatch.setattr(db, "ping", ping)

    response = client.get("/api/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "unavailable"}
