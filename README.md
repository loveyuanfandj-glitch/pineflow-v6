# PineFlow v6

PineFlow is a portfolio-ready TradingView automation project: a Pine Script v6
opening-range-breakout strategy sends order-fill alerts to a FastAPI gateway,
which maintains an idempotent paper-trading ledger in SQLite.

> PineFlow never sends live broker orders. It is educational software for
> demonstrating strategy engineering, webhook integration, and execution-state
> handling. Backtest results are not a promise of future performance.

## What it demonstrates

- Pine Script v6 strategy development with confirmed-bar signals
- Non-repainting higher-timeframe confirmation
- ATR-based position sizing, partial exits, and session controls
- TradingView order-fill JSON payloads
- Shared-secret validation and idempotent event processing
- Correct paper-position accounting for adds, reductions, closes, and reversals
- Decimal-based quantity, average-price, and realized-PnL calculations
- SQLite persistence, optional Discord notifications, Docker, tests, and CI

## Architecture

```mermaid
flowchart LR
    TV["TradingView<br/>Pine Script v6"] -->|Order-fill JSON| API["FastAPI<br/>Webhook gateway"]
    API --> AUTH["Secret validation<br/>and deduplication"]
    AUTH --> PAPER["Paper fill engine"]
    PAPER --> DB[("SQLite<br/>events + positions")]
    PAPER -. optional .-> DISCORD["Discord webhook"]
```

## Quick start

1. Set a webhook secret:

   ```bash
   cp .env.example .env
   # Edit PINEFLOW_WEBHOOK_SECRET in .env.
   ```

2. Start the API:

   ```bash
   docker compose up --build
   ```

   If the Docker Compose plugin is unavailable:

   ```bash
   docker build -t pineflow-v6 .
   docker run --rm -p 8000:8000 \
     -e PINEFLOW_WEBHOOK_SECRET='replace-with-your-secret' \
     -e PINEFLOW_DATABASE_PATH=/app/data/pineflow.db \
     -v pineflow-data:/app/data \
     pineflow-v6
   ```

3. Confirm it is healthy:

   ```bash
   curl http://localhost:8000/health
   ```

4. Send the sample fill after replacing the secret:

   ```bash
   curl -X POST http://localhost:8000/api/v1/webhooks/tradingview \
     -H 'Content-Type: application/json' \
     --data @examples/sample-alert.json
   ```

5. Inspect the paper ledger:

   ```bash
   curl http://localhost:8000/api/v1/positions
   curl 'http://localhost:8000/api/v1/events?limit=20'
   ```

Interactive API documentation is available at
[http://localhost:8000/docs](http://localhost:8000/docs).

## TradingView strategy

The strategy lives at
[`pine/pineflow_orb_strategy.pine`](pine/pineflow_orb_strategy.pine).
It uses:

- a configurable opening range and trading session;
- confirmed local-bar breakouts;
- fast/slow EMA, DMI/ADX, and confirmed higher-timeframe EMA filters;
- ATR-derived stops and equity-risk position sizing;
- two 50% take-profit orders;
- maximum daily loss, maximum drawdown, and daily trade limits;
- optional flattening when the trading session ends;
- an on-chart status dashboard.

See [`docs/tradingview-setup.md`](docs/tradingview-setup.md) for alert setup and
[`docs/backtest-methodology.md`](docs/backtest-methodology.md) before interpreting
any Strategy Tester output.

## Webhook contract

TradingView fills are expressed as signed inventory changes:

- `buy` adds to a long, reduces a short, or reverses from short to long.
- `sell` adds to a short, reduces a long, or reverses from long to short.

Example:

```json
{
  "secret": "replace-with-your-secret",
  "version": "1",
  "event_id": "pineflow-orb-v1-BTCUSDT-15-Long-2026-07-24T01:00:00Z",
  "strategy_id": "pineflow-orb-v1",
  "symbol": "BTCUSDT",
  "timeframe": "15",
  "action": "buy",
  "quantity": 2,
  "price": 100,
  "timestamp": "2026-07-24T01:00:00Z",
  "order_id": "Long"
}
```

`event_id` is the idempotency key. Resending the same event returns
`"status": "duplicate"` without applying the fill again.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/health` | Liveness and execution mode |
| `POST` | `/api/v1/webhooks/tradingview` | Validate and apply a paper fill |
| `GET` | `/api/v1/positions` | Current paper positions and realized PnL |
| `GET` | `/api/v1/events?limit=50` | Recent accepted fill events |

## Local development

Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
ruff check .
ruff format --check .
pytest
```

Run the API without Docker:

```bash
export PINEFLOW_WEBHOOK_SECRET='replace-with-a-long-random-secret'
uvicorn app.main:app --reload
```

## Repository layout

```text
pineflow-v6/
├── app/                    # FastAPI, ledger, paper broker, notifier
├── pine/                   # Pine Script v6 strategy
├── tests/                  # Unit and API tests
├── examples/               # Replayable webhook payload
├── docs/                   # Setup and backtest methodology
├── Dockerfile
├── docker-compose.yml
└── pyproject.toml
```

## Roadmap

- Paper account equity and unrealized PnL
- Prometheus metrics and structured audit logs
- Telegram notification adapter
- Exchange-testnet adapter behind an explicit feature flag
- Golden-file comparison against exported TradingView trades

## License

MIT. See [`LICENSE`](LICENSE).
