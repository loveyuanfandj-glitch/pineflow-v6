from __future__ import annotations

import logging
from datetime import UTC, datetime
from decimal import Decimal
from hmac import compare_digest
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, HTTPException, Query, status
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.config import Settings
from app.execution import (
    ExecutionError,
    OrderExecutor,
    create_order_executor,
)
from app.models import (
    DashboardSnapshot,
    DashboardSummary,
    EventView,
    HealthResponse,
    PositionView,
    TradingViewAlert,
    WebhookResponse,
)
from app.notifier import DiscordNotifier
from app.repository import Repository

logger = logging.getLogger(__name__)


def create_app(
    settings: Settings | None = None,
    order_executor: OrderExecutor | None = None,
) -> FastAPI:
    resolved_settings = settings or Settings.from_env()
    resolved_executor = order_executor or create_order_executor(resolved_settings)
    repository = Repository(resolved_settings.database_path)
    repository.initialize()
    notifier = DiscordNotifier(resolved_settings.discord_webhook_url)

    app = FastAPI(
        title="PineFlow v6",
        version="0.2.0",
        description="TradingView webhook gateway with paper, Binance, and Futu adapters.",
    )

    @app.get("/health", response_model=HealthResponse, tags=["system"])
    def health() -> HealthResponse:
        return HealthResponse(
            status="ok",
            execution_mode=resolved_executor.mode,
            live_trading_enabled=resolved_executor.live_trading_enabled,
        )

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
            try:
                execution = resolved_executor.place_order(alert)
            except ExecutionError as error:
                logger.exception("Broker execution failed for event %s", alert.event_id)
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="broker order was not accepted; inspect server logs",
                ) from error
            result = result.model_copy(update={"execution": execution})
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

    @app.get(
        "/api/v1/dashboard",
        response_model=DashboardSnapshot,
        tags=["operations"],
    )
    def dashboard() -> DashboardSnapshot:
        current_positions = repository.list_positions()
        recent_events = repository.list_events(50)
        return DashboardSnapshot(
            generated_at=datetime.now(UTC),
            health=HealthResponse(
                status="ok",
                execution_mode=resolved_executor.mode,
                live_trading_enabled=resolved_executor.live_trading_enabled,
            ),
            summary=DashboardSummary(
                processed_events=len(recent_events),
                active_positions=sum(position.side != "flat" for position in current_positions),
                total_realized_pnl=sum(
                    (position.realized_pnl for position in current_positions),
                    start=Decimal(0),
                ),
                gross_exposure=sum(
                    (
                        abs(position.quantity * position.average_price)
                        for position in current_positions
                    ),
                    start=Decimal(0),
                ),
            ),
            positions=current_positions,
            events=recent_events,
        )

    dashboard_dist = Path(__file__).resolve().parents[1] / "ui" / "dist"
    if dashboard_dist.is_dir():

        @app.get("/", include_in_schema=False)
        def dashboard_redirect() -> RedirectResponse:
            return RedirectResponse(url="/dashboard/")

        app.mount(
            "/dashboard",
            StaticFiles(directory=dashboard_dist, html=True),
            name="dashboard",
        )

    return app


app = create_app()
