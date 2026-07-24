from __future__ import annotations

import json
import logging
from urllib.request import Request, urlopen

from app.models import TradingViewAlert, WebhookResponse

logger = logging.getLogger(__name__)


class DiscordNotifier:
    def __init__(self, webhook_url: str | None) -> None:
        self.webhook_url = webhook_url

    def send_fill(
        self,
        alert: TradingViewAlert,
        result: WebhookResponse,
    ) -> None:
        if self.webhook_url is None:
            return
        message = (
            f"**{alert.strategy_id}** {alert.action.value.upper()} "
            f"{alert.quantity} {alert.symbol} @ {alert.price}\n"
            f"Shadow position: {result.position.side} {result.position.quantity} | "
            f"Realized PnL: {result.position.realized_pnl}"
        )
        request = Request(
            self.webhook_url,
            data=json.dumps({"content": message}).encode(),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        try:
            with urlopen(request, timeout=3):  # noqa: S310
                pass
        except OSError:
            logger.exception("Discord notification failed for event %s", alert.event_id)
