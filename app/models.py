from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PositiveDecimal = Annotated[Decimal, Field(gt=0)]


class AlertAction(StrEnum):
    BUY = "buy"
    SELL = "sell"


class OrderIntent(StrEnum):
    ENTRY = "entry"
    EXIT = "exit"


class TradingViewAlert(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    version: Literal["1", "2"]
    secret: str = Field(min_length=1, exclude=True)
    event_id: str = Field(min_length=1, max_length=200)
    strategy_id: str = Field(min_length=1, max_length=100)
    symbol: str = Field(min_length=1, max_length=50)
    timeframe: str = Field(min_length=1, max_length=20)
    action: AlertAction
    quantity: PositiveDecimal
    price: PositiveDecimal
    timestamp: datetime
    order_id: str = Field(min_length=1, max_length=100)
    intent: OrderIntent = OrderIntent.ENTRY

    @field_validator("timestamp")
    @classmethod
    def timestamp_must_include_timezone(cls, value: datetime) -> datetime:
        if value.tzinfo is None:
            raise ValueError("timestamp must include a timezone")
        return value


class PositionView(BaseModel):
    strategy_id: str
    symbol: str
    side: Literal["long", "short", "flat"]
    quantity: Decimal
    average_price: Decimal
    realized_pnl: Decimal
    updated_at: datetime


class WebhookResponse(BaseModel):
    status: Literal["processed", "duplicate"]
    event_id: str
    position: PositionView
    execution: ExecutionResult | None = None


class EventView(BaseModel):
    event_id: str
    strategy_id: str
    symbol: str
    timeframe: str
    action: AlertAction
    quantity: Decimal
    price: Decimal
    source_timestamp: datetime
    order_id: str
    received_at: datetime
    intent: OrderIntent


class HealthResponse(BaseModel):
    status: Literal["ok"]
    execution_mode: Literal["paper", "binance_futures", "futu"]
    live_trading_enabled: bool


class DashboardSummary(BaseModel):
    processed_events: int
    active_positions: int
    total_realized_pnl: Decimal
    gross_exposure: Decimal


class DashboardSnapshot(BaseModel):
    generated_at: datetime
    health: HealthResponse
    summary: DashboardSummary
    positions: list[PositionView]
    events: list[EventView]


class ExecutionResult(BaseModel):
    venue: Literal["paper", "binance_usdm", "futu"]
    environment: Literal["paper", "testnet", "simulate", "live"]
    status: str
    broker_order_id: str
    client_order_id: str
