from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import app.execution
from app.config import Settings
from app.execution import (
    BinanceFuturesOrderExecutor,
    FutuOrderExecutor,
    PaperOrderExecutor,
    create_order_executor,
)
from app.models import TradingViewAlert


def make_alert(**overrides: object) -> TradingViewAlert:
    payload: dict[str, object] = {
        "version": "2",
        "secret": "test-secret",
        "event_id": "pineflow-ict-v1-BTCUSDT-1-Long-2026-07-24T01:00:00Z",
        "strategy_id": "pineflow-ict-v1",
        "symbol": "BINANCE:BTCUSDT.P",
        "timeframe": "1",
        "action": "buy",
        "quantity": "0.002",
        "price": "65000",
        "timestamp": "2026-07-24T01:00:00Z",
        "order_id": "ICT Long",
        "intent": "entry",
    }
    payload.update(overrides)
    return TradingViewAlert.model_validate(payload)


class FakeBinanceRestAPI:
    def __init__(self) -> None:
        self.order: dict[str, object] = {}

    def new_order(self, **order: object) -> SimpleNamespace:
        self.order = order
        data = SimpleNamespace(
            order_id=12345,
            status="FILLED",
            client_order_id=order["new_client_order_id"],
        )
        return SimpleNamespace(data=lambda: data)


class FakeFutuContext:
    def __init__(self) -> None:
        self.order: dict[str, object] = {}
        self.closed = False

    def place_order(self, **order: object) -> tuple[int, dict[str, str]]:
        self.order = order
        return 0, {"order_id": "7788", "order_status": "SUBMITTING"}

    def close(self) -> None:
        self.closed = True


# Validates paper execution reports a simulated order without calling an external venue.
def test_paper_executor_returns_simulated_result() -> None:
    result = PaperOrderExecutor().place_order(make_alert())

    assert result.venue == "paper"
    assert result.environment == "paper"
    assert result.status == "simulated"


# Validates Binance futures orders normalize TradingView symbols and mark exits reduce-only.
def test_binance_executor_builds_reduce_only_market_order() -> None:
    rest_api = FakeBinanceRestAPI()
    client = SimpleNamespace(rest_api=rest_api)
    settings = Settings(
        webhook_secret="secret",
        database_path=Path("unused.db"),
        execution_mode="binance_futures",
        binance_api_key="key",
        binance_api_secret="secret",
    )
    executor = BinanceFuturesOrderExecutor(settings, client=client)

    result = executor.place_order(
        make_alert(action="sell", order_id="ICT Long Exit", intent="exit")
    )

    assert rest_api.order["symbol"] == "BTCUSDT"
    assert rest_api.order["side"] == "SELL"
    assert rest_api.order["type"] == "MARKET"
    assert rest_api.order["reduce_only"] == "true"
    assert result.environment == "testnet"
    assert result.broker_order_id == "12345"


# Validates the lazy Binance SDK factory reads the REST Testnet URL from binance-common.
def test_binance_executor_builds_testnet_client(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    captured_configuration: dict[str, object] = {}

    def configure(**values: object) -> dict[str, object]:
        captured_configuration.update(values)
        return values

    sdk = SimpleNamespace(
        ConfigurationRestAPI=configure,
        DerivativesTradingUsdsFutures=lambda **values: values,
    )
    constants = SimpleNamespace(
        DERIVATIVES_TRADING_USDS_FUTURES_REST_API_PROD_URL="https://prod.example",
        DERIVATIVES_TRADING_USDS_FUTURES_REST_API_TESTNET_URL="https://test.example",
    )

    def fake_import(module_name: str) -> Any:
        if module_name == "binance_common.constants":
            return constants
        return sdk

    monkeypatch.setattr(app.execution, "import_module", fake_import)
    settings = Settings(
        webhook_secret="secret",
        database_path=Path("unused.db"),
        execution_mode="binance_futures",
        binance_api_key="key",
        binance_api_secret="secret",
    )

    BinanceFuturesOrderExecutor(settings)._get_client()

    assert captured_configuration["base_path"] == "https://test.example"


# Validates Futu simulated orders use OpenD, add the configured market prefix, and close context.
def test_futu_executor_places_simulated_limit_order() -> None:
    context = FakeFutuContext()
    sdk = SimpleNamespace(
        OpenSecTradeContext=lambda **_: context,
        TrdMarket=SimpleNamespace(US="US"),
        SecurityFirm=SimpleNamespace(FUTUSECURITIES="FUTUSECURITIES"),
        TrdSide=SimpleNamespace(BUY="BUY", SELL="SELL"),
        OrderType=SimpleNamespace(NORMAL="NORMAL"),
        TrdEnv=SimpleNamespace(REAL="REAL", SIMULATE="SIMULATE"),
        RET_OK=0,
    )
    settings = Settings(
        webhook_secret="secret",
        database_path=Path("unused.db"),
        execution_mode="futu",
        futu_market="US",
    )
    executor = FutuOrderExecutor(settings, sdk=sdk)

    result = executor.place_order(make_alert(symbol="NASDAQ:AAPL", quantity="1"))

    assert context.order["code"] == "US.AAPL"
    assert context.order["trd_env"] == "SIMULATE"
    assert context.order["order_type"] == "NORMAL"
    assert context.closed is True
    assert result.broker_order_id == "7788"


# Validates external execution modes reject missing credentials and unsupported configuration.
def test_executor_factory_validates_execution_mode() -> None:
    missing_binance_credentials = Settings(
        webhook_secret="secret",
        database_path=Path("unused.db"),
        execution_mode="binance_futures",
    )
    invalid_mode = Settings(
        webhook_secret="secret",
        database_path=Path("unused.db"),
        execution_mode="unknown",
    )

    with pytest.raises(ValueError, match="BINANCE_API_KEY"):
        create_order_executor(missing_binance_credentials)
    with pytest.raises(ValueError, match="must be paper"):
        create_order_executor(invalid_mode)
