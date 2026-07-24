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


class TradingViewAlert(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    version: Literal["1"]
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


class HealthResponse(BaseModel):
    status: Literal["ok"]
    execution_mode: Literal["paper"]
