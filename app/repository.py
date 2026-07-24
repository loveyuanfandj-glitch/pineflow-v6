from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import UTC, datetime
from decimal import Decimal
from pathlib import Path

from app.broker import PositionState, apply_fill
from app.models import (
    AlertAction,
    EventView,
    PositionView,
    TradingViewAlert,
    WebhookResponse,
)


@dataclass(frozen=True, slots=True)
class StoredPosition:
    state: PositionState
    updated_at: datetime


class Repository:
    def __init__(self, database_path: Path) -> None:
        self.database_path = database_path

    def initialize(self) -> None:
        self.database_path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as connection:
            connection.executescript(
                """
                CREATE TABLE IF NOT EXISTS events (
                    event_id TEXT PRIMARY KEY,
                    strategy_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    timeframe TEXT NOT NULL,
                    action TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    price TEXT NOT NULL,
                    source_timestamp TEXT NOT NULL,
                    order_id TEXT NOT NULL,
                    intent TEXT NOT NULL DEFAULT 'entry',
                    received_at TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS positions (
                    strategy_id TEXT NOT NULL,
                    symbol TEXT NOT NULL,
                    quantity TEXT NOT NULL,
                    average_price TEXT NOT NULL,
                    realized_pnl TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    PRIMARY KEY (strategy_id, symbol)
                );
                """
            )
            event_columns = {
                row["name"] for row in connection.execute("PRAGMA table_info(events)").fetchall()
            }
            if "intent" not in event_columns:
                connection.execute(
                    "ALTER TABLE events ADD COLUMN intent TEXT NOT NULL DEFAULT 'entry'"
                )

    def process_alert(self, alert: TradingViewAlert) -> WebhookResponse:
        received_at = datetime.now(UTC)
        with self._connect() as connection:
            connection.execute("BEGIN IMMEDIATE")
            duplicate = connection.execute(
                "SELECT 1 FROM events WHERE event_id = ?",
                (alert.event_id,),
            ).fetchone()
            if duplicate:
                stored_position = self._get_position(connection, alert.strategy_id, alert.symbol)
                connection.commit()
                return WebhookResponse(
                    status="duplicate",
                    event_id=alert.event_id,
                    position=self._to_position_view(
                        alert.strategy_id, alert.symbol, stored_position
                    ),
                )

            current_position = self._get_position(connection, alert.strategy_id, alert.symbol)
            next_state = apply_fill(
                current_position.state,
                alert.action,
                alert.quantity,
                alert.price,
            )
            connection.execute(
                """
                INSERT INTO events (
                    event_id,
                    strategy_id,
                    symbol,
                    timeframe,
                    action,
                    quantity,
                    price,
                    source_timestamp,
                    order_id,
                    intent,
                    received_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    alert.event_id,
                    alert.strategy_id,
                    alert.symbol,
                    alert.timeframe,
                    alert.action.value,
                    str(alert.quantity),
                    str(alert.price),
                    alert.timestamp.isoformat(),
                    alert.order_id,
                    alert.intent.value,
                    received_at.isoformat(),
                ),
            )
            connection.execute(
                """
                INSERT INTO positions (
                    strategy_id,
                    symbol,
                    quantity,
                    average_price,
                    realized_pnl,
                    updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(strategy_id, symbol) DO UPDATE SET
                    quantity = excluded.quantity,
                    average_price = excluded.average_price,
                    realized_pnl = excluded.realized_pnl,
                    updated_at = excluded.updated_at
                """,
                (
                    alert.strategy_id,
                    alert.symbol,
                    str(next_state.quantity),
                    str(next_state.average_price),
                    str(next_state.realized_pnl),
                    received_at.isoformat(),
                ),
            )
            connection.commit()

        return WebhookResponse(
            status="processed",
            event_id=alert.event_id,
            position=self._to_position_view(
                alert.strategy_id,
                alert.symbol,
                StoredPosition(state=next_state, updated_at=received_at),
            ),
        )

    def list_positions(self) -> list[PositionView]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    strategy_id,
                    symbol,
                    quantity,
                    average_price,
                    realized_pnl,
                    updated_at
                FROM positions
                ORDER BY updated_at DESC
                """
            ).fetchall()
        return [
            PositionView(
                strategy_id=row["strategy_id"],
                symbol=row["symbol"],
                side=self._side(Decimal(row["quantity"])),
                quantity=Decimal(row["quantity"]),
                average_price=Decimal(row["average_price"]),
                realized_pnl=Decimal(row["realized_pnl"]),
                updated_at=datetime.fromisoformat(row["updated_at"]),
            )
            for row in rows
        ]

    def list_events(self, limit: int) -> list[EventView]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    event_id,
                    strategy_id,
                    symbol,
                    timeframe,
                    action,
                    quantity,
                    price,
                    source_timestamp,
                    order_id,
                    intent,
                    received_at
                FROM events
                ORDER BY received_at DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [
            EventView(
                event_id=row["event_id"],
                strategy_id=row["strategy_id"],
                symbol=row["symbol"],
                timeframe=row["timeframe"],
                action=AlertAction(row["action"]),
                quantity=Decimal(row["quantity"]),
                price=Decimal(row["price"]),
                source_timestamp=datetime.fromisoformat(row["source_timestamp"]),
                order_id=row["order_id"],
                intent=row["intent"],
                received_at=datetime.fromisoformat(row["received_at"]),
            )
            for row in rows
        ]

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.database_path, timeout=10)
        connection.row_factory = sqlite3.Row
        return connection

    def _get_position(
        self,
        connection: sqlite3.Connection,
        strategy_id: str,
        symbol: str,
    ) -> StoredPosition:
        row = connection.execute(
            """
            SELECT quantity, average_price, realized_pnl, updated_at
            FROM positions
            WHERE strategy_id = ? AND symbol = ?
            """,
            (strategy_id, symbol),
        ).fetchone()
        if row is None:
            return StoredPosition(state=PositionState(), updated_at=datetime.now(UTC))
        return StoredPosition(
            state=PositionState(
                quantity=Decimal(row["quantity"]),
                average_price=Decimal(row["average_price"]),
                realized_pnl=Decimal(row["realized_pnl"]),
            ),
            updated_at=datetime.fromisoformat(row["updated_at"]),
        )

    @staticmethod
    def _to_position_view(
        strategy_id: str,
        symbol: str,
        stored_position: StoredPosition,
    ) -> PositionView:
        return PositionView(
            strategy_id=strategy_id,
            symbol=symbol,
            side=stored_position.state.side,
            quantity=stored_position.state.quantity,
            average_price=stored_position.state.average_price,
            realized_pnl=stored_position.state.realized_pnl,
            updated_at=stored_position.updated_at,
        )

    @staticmethod
    def _side(quantity: Decimal) -> str:
        if quantity > 0:
            return "long"
        if quantity < 0:
            return "short"
        return "flat"
