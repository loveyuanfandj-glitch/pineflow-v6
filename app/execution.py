from __future__ import annotations

from hashlib import sha256
from importlib import import_module
from typing import Any, Protocol

from app.config import Settings
from app.models import AlertAction, ExecutionResult, OrderIntent, TradingViewAlert


class ExecutionError(RuntimeError):
    """Raised when an external broker does not accept an order request."""


class OrderExecutor(Protocol):
    mode: str
    live_trading_enabled: bool

    def place_order(self, alert: TradingViewAlert) -> ExecutionResult: ...


class PaperOrderExecutor:
    mode = "paper"
    live_trading_enabled = False

    def place_order(self, alert: TradingViewAlert) -> ExecutionResult:
        return ExecutionResult(
            venue="paper",
            environment="paper",
            status="simulated",
            broker_order_id=alert.event_id,
            client_order_id=_client_order_id(alert.event_id),
        )


class BinanceFuturesOrderExecutor:
    mode = "binance_futures"

    def __init__(self, settings: Settings, client: Any | None = None) -> None:
        self.settings = settings
        self.live_trading_enabled = settings.live_trading_enabled
        self._client = client

    def place_order(self, alert: TradingViewAlert) -> ExecutionResult:
        if alert.version != "2":
            raise ExecutionError("Binance execution requires a version 2 alert")

        client_order_id = _client_order_id(alert.event_id)
        response = self._get_client().rest_api.new_order(
            symbol=_binance_symbol(alert.symbol),
            side=alert.action.value.upper(),
            type="MARKET",
            position_side="BOTH",
            reduce_only="true" if alert.intent is OrderIntent.EXIT else None,
            quantity=float(alert.quantity),
            new_client_order_id=client_order_id,
            new_order_resp_type="RESULT",
            recv_window=self.settings.binance_recv_window,
        )
        data = response.data()
        if data is None or data.order_id is None:
            raise ExecutionError("Binance returned an order response without an order ID")

        return ExecutionResult(
            venue="binance_usdm",
            environment="live" if self.live_trading_enabled else "testnet",
            status=(data.status or "accepted").lower(),
            broker_order_id=str(data.order_id),
            client_order_id=data.client_order_id or client_order_id,
        )

    def _get_client(self) -> Any:
        if self._client is not None:
            return self._client
        try:
            sdk = import_module(
                "binance_sdk_derivatives_trading_usds_futures.derivatives_trading_usds_futures"
            )
            constants = import_module("binance_common.constants")
        except ImportError as error:
            raise ExecutionError(
                "Install the Binance adapter with: pip install -e '.[binance]'"
            ) from error

        base_path = (
            constants.DERIVATIVES_TRADING_USDS_FUTURES_REST_API_PROD_URL
            if self.live_trading_enabled
            else constants.DERIVATIVES_TRADING_USDS_FUTURES_REST_API_TESTNET_URL
        )
        configuration = sdk.ConfigurationRestAPI(
            api_key=self.settings.binance_api_key,
            api_secret=self.settings.binance_api_secret,
            base_path=base_path,
        )
        self._client = sdk.DerivativesTradingUsdsFutures(config_rest_api=configuration)
        return self._client


class FutuOrderExecutor:
    mode = "futu"

    def __init__(self, settings: Settings, sdk: Any | None = None) -> None:
        self.settings = settings
        self.live_trading_enabled = settings.live_trading_enabled
        self._sdk = sdk

    def place_order(self, alert: TradingViewAlert) -> ExecutionResult:
        if alert.version != "2":
            raise ExecutionError("Futu execution requires a version 2 alert")

        sdk = self._get_sdk()
        trade_context = sdk.OpenSecTradeContext(
            filter_trdmarket=getattr(sdk.TrdMarket, self.settings.futu_market),
            host=self.settings.futu_host,
            port=self.settings.futu_port,
            security_firm=sdk.SecurityFirm.FUTUSECURITIES,
        )
        try:
            self._unlock_if_configured(sdk, trade_context)
            order_kwargs: dict[str, object] = {
                "price": float(alert.price),
                "qty": float(alert.quantity),
                "code": _futu_symbol(alert.symbol, self.settings.futu_market),
                "trd_side": (
                    sdk.TrdSide.BUY if alert.action is AlertAction.BUY else sdk.TrdSide.SELL
                ),
                "order_type": sdk.OrderType.NORMAL,
                "trd_env": (sdk.TrdEnv.REAL if self.live_trading_enabled else sdk.TrdEnv.SIMULATE),
                "remark": _client_order_id(alert.event_id),
            }
            if self.settings.futu_account_id:
                order_kwargs["acc_id"] = self.settings.futu_account_id

            return_code, data = trade_context.place_order(**order_kwargs)
            if return_code != sdk.RET_OK:
                raise ExecutionError("Futu rejected the order request")

            broker_order_id = _first_value(data, "order_id")
            status = _first_value(data, "order_status")
            return ExecutionResult(
                venue="futu",
                environment="live" if self.live_trading_enabled else "simulate",
                status=str(status).lower(),
                broker_order_id=str(broker_order_id),
                client_order_id=str(order_kwargs["remark"]),
            )
        finally:
            trade_context.close()

    def _get_sdk(self) -> Any:
        if self._sdk is not None:
            return self._sdk
        try:
            self._sdk = import_module("futu")
        except ImportError as error:
            raise ExecutionError(
                "Install the Futu adapter with: pip install -e '.[futu]'"
            ) from error
        return self._sdk

    def _unlock_if_configured(self, sdk: Any, trade_context: Any) -> None:
        if not self.live_trading_enabled or not self.settings.futu_unlock_password:
            return
        return_code, _ = trade_context.unlock_trade(self.settings.futu_unlock_password)
        if return_code != sdk.RET_OK:
            raise ExecutionError("Futu OpenD trade unlock failed")


def create_order_executor(settings: Settings) -> OrderExecutor:
    if settings.execution_mode == "paper":
        return PaperOrderExecutor()
    if settings.execution_mode == "binance_futures":
        if not settings.binance_api_key or not settings.binance_api_secret:
            raise ValueError(
                "Binance execution requires PINEFLOW_BINANCE_API_KEY and "
                "PINEFLOW_BINANCE_API_SECRET"
            )
        return BinanceFuturesOrderExecutor(settings)
    if settings.execution_mode == "futu":
        return FutuOrderExecutor(settings)
    raise ValueError("PINEFLOW_EXECUTION_MODE must be paper, binance_futures, or futu")


def _client_order_id(event_id: str) -> str:
    return f"pf-{sha256(event_id.encode()).hexdigest()[:32]}"


def _binance_symbol(symbol: str) -> str:
    return symbol.rsplit(":", maxsplit=1)[-1].removesuffix(".P").upper()


def _futu_symbol(symbol: str, market: str) -> str:
    normalized = symbol.rsplit(":", maxsplit=1)[-1].upper()
    if normalized.startswith(("HK.", "US.", "SG.", "JP.")):
        return normalized
    return f"{market}.{normalized}"


def _first_value(data: Any, key: str) -> Any:
    column = data[key]
    if hasattr(column, "iloc"):
        return column.iloc[0]
    if isinstance(column, (list, tuple)):
        return column[0]
    return column
