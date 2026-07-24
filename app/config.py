from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    webhook_secret: str
    database_path: Path
    discord_webhook_url: str | None = None
    execution_mode: str = "paper"
    live_trading_enabled: bool = False
    binance_api_key: str = ""
    binance_api_secret: str = ""
    binance_recv_window: int = 5000
    futu_host: str = "127.0.0.1"
    futu_port: int = 11111
    futu_market: str = "US"
    futu_account_id: int = 0
    futu_unlock_password: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            webhook_secret=os.getenv("PINEFLOW_WEBHOOK_SECRET", "dev-only-secret"),
            database_path=Path(os.getenv("PINEFLOW_DATABASE_PATH", "data/pineflow.db")),
            discord_webhook_url=os.getenv("PINEFLOW_DISCORD_WEBHOOK_URL") or None,
            execution_mode=os.getenv("PINEFLOW_EXECUTION_MODE", "paper").lower(),
            live_trading_enabled=_env_flag("PINEFLOW_LIVE_TRADING_ENABLED"),
            binance_api_key=os.getenv("PINEFLOW_BINANCE_API_KEY", ""),
            binance_api_secret=os.getenv("PINEFLOW_BINANCE_API_SECRET", ""),
            binance_recv_window=int(os.getenv("PINEFLOW_BINANCE_RECV_WINDOW", "5000")),
            futu_host=os.getenv("PINEFLOW_FUTU_HOST", "127.0.0.1"),
            futu_port=int(os.getenv("PINEFLOW_FUTU_PORT", "11111")),
            futu_market=os.getenv("PINEFLOW_FUTU_MARKET", "US").upper(),
            futu_account_id=int(os.getenv("PINEFLOW_FUTU_ACCOUNT_ID", "0")),
            futu_unlock_password=os.getenv("PINEFLOW_FUTU_UNLOCK_PASSWORD", ""),
        )


def _env_flag(name: str) -> bool:
    return os.getenv(name, "").lower() in {"1", "true", "yes", "on"}
