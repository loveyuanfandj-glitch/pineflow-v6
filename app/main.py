from __future__ import annotations

from hmac import compare_digest

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, status

from app.config import Settings
from app.models import (
    EventView,
    HealthResponse,
    PositionView,
    TradingViewAlert,
    WebhookResponse,
)
from app.notifier import DiscordNotifier
from app.repository import Repository


def create_app(settings: Settings | None = None) -> FastAPI:
    resolved_settings = settings or Settings.from_env()
    repository = Repository(resolved_settings.database_path)
    repository.initialize()
    notifier = DiscordNotifier(resolved_settings.discord_webhook_url)

    app = FastAPI(
        title="PineFlow v6",
        version="0.1.0",
        description="Paper-trading gateway for TradingView strategy order-fill alerts.",
    )

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        return HealthResponse(status="ok", execution_mode="paper")

    @app.post(
        "/api/v1/webhooks/tradingview",
        response_model=WebhookResponse,
        tags=["webhooks"],
    )
    def tradingview_webhook(
        alert: TradingViewAlert,
        background_tasks: BackgroundTasks,
    ) -> WebhookResponse:
        if not compare_digest(alert.secret, resolved_settings.webhook_secret):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="invalid webhook secret",
            )
        result = repository.process_alert(alert)
        if result.status == "processed":
            background_tasks.add_task(notifier.send_fill, alert, result)
        return result

    @app.get(
        "/api/v1/positions",
        response_model=list[PositionView],
        tags=["paper trading"],
    )
    def positions() -> list[PositionView]:
        return repository.list_positions()

    @app.get(
        "/api/v1/events",
        response_model=list[EventView],
        tags=["paper trading"],
    )
    def events(limit: int = Query(default=50, ge=1, le=100)) -> list[EventView]:
        return repository.list_events(limit)

    return app


app = create_app()
