# Operations Console

The PineFlow console turns the webhook gateway and Decimal position ledger into
an operator-facing product surface. It is intentionally useful in two modes:

1. **Live API mode** reads the running FastAPI service.
2. **Presentation mode** uses a deterministic, clearly labelled dataset when
   the API is unavailable. This makes screenshots and UI development
   reproducible without implying that sample figures are live trading results.

## Architecture

```mermaid
sequenceDiagram
    participant Operator
    participant UI as React console
    participant API as FastAPI
    participant DB as SQLite ledger
    participant Broker as Execution adapter

    UI->>API: GET /api/v1/dashboard
    API->>DB: Read positions + recent events
    API-->>UI: Health + summary + inventory + events
    Operator->>UI: Compose signed signal
    UI->>API: POST /api/v1/webhooks/tradingview
    API->>DB: Authenticate + idempotent fill
    API->>Broker: Route accepted order
    API-->>UI: Position + execution result
```

The dashboard snapshot is assembled from the same repository methods used by
the public position and event endpoints. Gross exposure is the sum of absolute
`quantity × average_price`; realized PnL is the sum of the persisted position
ledgers. No private credential is returned to the browser.

## Local development

Start the API:

```bash
export PINEFLOW_WEBHOOK_SECRET='replace-with-a-long-random-secret'
export PINEFLOW_DATABASE_PATH=data/pineflow.db
uvicorn app.main:app --reload
```

Start the frontend:

```bash
cd ui
npm ci
npm run dev
```

Open `http://127.0.0.1:4173/dashboard/`. Vite proxies API calls to
`http://127.0.0.1:8000`.

## Production build

```bash
cd ui
npm run check
npm run test
npm run build
```

When `ui/dist` exists, FastAPI mounts it at `/dashboard`. The repository
Dockerfile performs this build in a dedicated Node stage and copies only the
static output into the Python runtime image.

## Signal replay safety

- The composer never receives or stores the server secret.
- The operator must enter the secret for every browser session.
- The backend continues to perform constant-time secret comparison.
- Every replay receives a new event ID; TradingView retries remain protected by
  the normal database idempotency key.
- Paper execution is the default. The console does not bypass the existing
  `PINEFLOW_LIVE_TRADING_ENABLED` boundary.

## Verification

```bash
# Backend contract and aggregate endpoint
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/pytest

# Frontend types, behavior, and production bundle
cd ui
npm run check
npm run test
npm run build
```

The frontend test verifies that the operator view remains explicit and usable
when the API is offline. The backend test verifies the aggregate PnL, exposure,
event, position, and health response used by the console.

## Screenshot provenance

- `docs/images/dashboard-overview.jpg` is the default portfolio view.
- `docs/images/signal-replay.jpg` shows the signed webhook composer.

Both images were captured from the running Vite application at a 1920×936
browser viewport. The visible `PRESENTATION DATA` label identifies the
deterministic screenshot dataset.
