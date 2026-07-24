from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app


@pytest.fixture
def client(tmp_path: Path) -> Iterator[TestClient]:
    app = create_app(
        Settings(
            webhook_secret="test-secret",
            database_path=tmp_path / "pineflow.db",
        )
    )
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def alert_payload() -> dict[str, object]:
    return {
        "version": "2",
        "secret": "test-secret",
        "event_id": "Long-2026-07-24T01:00:00Z",
        "strategy_id": "pineflow-orb-v1",
        "symbol": "BTCUSDT",
        "timeframe": "15",
        "action": "buy",
        "quantity": "2",
        "price": "100",
        "timestamp": "2026-07-24T01:00:00Z",
        "order_id": "Long",
        "intent": "entry",
    }
