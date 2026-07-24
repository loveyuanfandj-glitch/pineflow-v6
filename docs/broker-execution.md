# Broker execution

PineFlow starts in `paper` mode. Binance and Futu are optional adapters and are
never contacted by the automated test suite.

## Safety gate

`PINEFLOW_LIVE_TRADING_ENABLED=false` is the default:

- `binance_futures` routes to Binance Futures Testnet.
- `futu` sends orders to the Futu simulated trading environment.

Setting the flag to `true` switches the selected adapter to its real trading
environment. Use API keys without withdrawal permission, restrict Binance keys
by IP, protect the webhook with HTTPS, and do not put credentials in Pine,
TradingView alert messages, source control, or logs.

## Binance USD-M Futures

Install the official modular SDK:

```bash
python -m pip install -e '.[binance]'
```

Configure a Futures Demo/Testnet key:

```bash
export PINEFLOW_EXECUTION_MODE=binance_futures
export PINEFLOW_LIVE_TRADING_ENABLED=false
export PINEFLOW_BINANCE_API_KEY='...'
export PINEFLOW_BINANCE_API_SECRET='...'
```

The adapter sends `MARKET` orders through the official USDⓈ-M Futures SDK. It
uses one-way mode (`positionSide=BOTH`) and marks version 2 exit alerts as
`reduceOnly`. The TradingView quantity must already satisfy the contract's
minimum quantity and step-size filters.

The event ID is hashed into a Binance-compatible `newClientOrderId`, which is
also returned by the webhook response.

References:

- [Binance USDⓈ-M Futures quick start](https://developers.binance.com/en/docs/products/derivatives-trading-usds-futures/quick-start)
- [Official Binance Python connectors](https://github.com/binance/binance-connector-python)

## Futu OpenD

Install Futu's Python SDK and start OpenD:

```bash
python -m pip install -e '.[futu]'
export PINEFLOW_EXECUTION_MODE=futu
export PINEFLOW_LIVE_TRADING_ENABLED=false
export PINEFLOW_FUTU_HOST=127.0.0.1
export PINEFLOW_FUTU_PORT=11111
export PINEFLOW_FUTU_MARKET=US
```

Symbols without a market prefix are converted using `PINEFLOW_FUTU_MARKET`.
For example, `NASDAQ:AAPL` becomes `US.AAPL`. Set an explicit account ID when
OpenD exposes more than one applicable account.

The adapter submits a `NORMAL` limit order at the TradingView fill price because
Futu market-order availability differs by market and instrument. Simulated
orders use `TrdEnv.SIMULATE`; live orders use `TrdEnv.REAL`. A live OpenD
session can be unlocked in the OpenD GUI, or with
`PINEFLOW_FUTU_UNLOCK_PASSWORD`.

Reference:

- [Futu place-order API](https://openapi.futunn.com/futu-api-doc/trade/place-order.html)

## Delivery and reconciliation

SQLite deduplicates an event before an external adapter is called, so a repeated
TradingView delivery is not submitted twice automatically. The local position
is a shadow ledger based on the TradingView fill, not a broker-confirmed
position.

If an adapter times out or returns an ambiguous error, PineFlow returns HTTP 502
and does not automatically resubmit the same event. Reconcile the
`newClientOrderId` or Futu remark against the broker before deciding whether a
manual order or a new event is appropriate.

Production systems should add broker order/fill streams, durable execution
status, cancellation handling, reconciliation jobs, metrics, and operator
alerts before managing meaningful capital.
