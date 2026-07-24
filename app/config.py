from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True, slots=True)
class Settings:
    webhook_secret: str
    database_path: Path
    discord_webhook_url: str | None = None

    @classmethod
    def from_env(cls) -> Settings:
        return cls(
            webhook_secret=os.getenv("PINEFLOW_WEBHOOK_SECRET", "dev-only-secret"),
            database_path=Path(os.getenv("PINEFLOW_DATABASE_PATH", "data/pineflow.db")),
            discord_webhook_url=os.getenv("PINEFLOW_DISCORD_WEBHOOK_URL") or None,
        )
