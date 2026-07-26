from __future__ import annotations

from copy import deepcopy
from decimal import Decimal

from fastapi.testclient import TestClient


# Validates bad shared secrets are rejected before an event or position is persisted.
def test_webhook_rejects_invalid_secret(
    client: TestClient,
    alert_payload: dict[str, object],
) -> None:
    alert_payload["secret"] = "wrong-secret"

    response = client.post("/api/v1/webhooks/tradingview", json=alert_payload)

    assert response.status_code == 401
    assert response.json() == {"detail": "invalid webhook secret"}
    assert client.get("/api/v1/events").json() == []
    assert client.get("/api/v1/positions").json() == []


# Validates event IDs are idempotent so TradingView retries cannot double the paper position.
def test_webhook_deduplicates_retried_events(
    client: TestClient,
    alert_payload: dict[str, object],
) -> None:
    first_response = client.post(
        "/api/v1/webhooks/tradingview",
        json=alert_payload,
    )
    duplicate_response = client.post(
        "/api/v1/webhooks/tradingview",
        json=alert_payload,
    )

    assert first_response.status_code == 200
    assert first_response.json()["status"] == "processed"
    assert first_response.json()["execution"]["status"] == "simulated"
    assert duplicate_response.status_code == 200
    assert duplicate_response.json()["status"] == "duplicate"
    assert duplicate_response.json()["execution"] is None
    assert Decimal(str(duplicate_response.json()["position"]["quantity"])) == Decimal("2")
    assert len(client.get("/api/v1/events").json()) == 1


# Validates buy/sell fills can reverse and close a position while preserving realized PnL.
def test_webhook_tracks_reversal_and_close(
    client: TestClient,
    alert_payload: dict[str, object],
) -> None:
    client.post("/api/v1/webhooks/tradingview", json=alert_payload)

    reversal = deepcopy(alert_payload)
    reversal.update(
        {
            "event_id": "Short-2026-07-24T02:00:00Z",
            "action": "sell",
            "quantity": "3",
            "price": "90",
            "timestamp": "2026-07-24T02:00:00Z",
            "order_id": "Short",
        }
    )
    reversal_response = client.post(
        "/api/v1/webhooks/tradingview",
        json=reversal,
    )

    assert reversal_response.json()["position"]["side"] == "short"
    assert Decimal(str(reversal_response.json()["position"]["quantity"])) == Decimal("-1")
    assert Decimal(str(reversal_response.json()["position"]["realized_pnl"])) == Decimal("-20")

    close = deepcopy(alert_payload)
    close.update(
        {
            "event_id": "Cover-2026-07-24T03:00:00Z",
            "action": "buy",
            "quantity": "1",
            "price": "80",
            "timestamp": "2026-07-24T03:00:00Z",
            "order_id": "Cover",
        }
    )
    close_response = client.post(
        "/api/v1/webhooks/tradingview",
        json=close,
    )

    position = close_response.json()["position"]
    assert position["side"] == "flat"
    assert Decimal(str(position["quantity"])) == Decimal("0")
    assert Decimal(str(position["average_price"])) == Decimal("0")
    assert Decimal(str(position["realized_pnl"])) == Decimal("-10")


# Validates health, event history, position history, and event-list limit boundaries.
def test_read_endpoints_expose_paper_trading_state(
    client: TestClient,
    alert_payload: dict[str, object],
) -> None:
    client.post("/api/v1/webhooks/tradingview", json=alert_payload)

    health = client.get("/health")
    events = client.get("/api/v1/events", params={"limit": 1})
    positions = client.get("/api/v1/positions")
    invalid_limit = client.get("/api/v1/events", params={"limit": 101})

    assert health.json() == {
        "status": "ok",
        "execution_mode": "paper",
        "live_trading_enabled": False,
    }
    assert events.status_code == 200
    assert events.json()[0]["event_id"] == alert_payload["event_id"]
    assert positions.status_code == 200
    assert positions.json()[0]["side"] == "long"
    assert invalid_limit.status_code == 422


# Validates the dashboard aggregates exposure, PnL, positions, events, and execution health.
def test_dashboard_snapshot_aggregates_operational_state(
    client: TestClient,
    alert_payload: dict[str, object],
) -> None:
    client.post("/api/v1/webhooks/tradingview", json=alert_payload)

    response = client.get("/api/v1/dashboard")

    assert response.status_code == 200
    snapshot = response.json()
    assert snapshot["health"] == {
        "status": "ok",
        "execution_mode": "paper",
        "live_trading_enabled": False,
    }
    assert snapshot["summary"] == {
        "processed_events": 1,
        "active_positions": 1,
        "total_realized_pnl": "0",
        "gross_exposure": "200",
    }
    assert snapshot["positions"][0]["symbol"] == alert_payload["symbol"]
    assert snapshot["events"][0]["event_id"] == alert_payload["event_id"]
