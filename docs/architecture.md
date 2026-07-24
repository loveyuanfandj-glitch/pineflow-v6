# Architecture

## Event flow

1. TradingView's broker emulator fills a strategy order.
2. The strategy alert renders a versioned JSON message.
3. FastAPI validates the payload and shared secret.
4. SQLite begins an immediate transaction.
5. An existing `event_id` returns the current position as a duplicate.
6. A new event is applied as a buy or sell inventory delta.
7. The event and resulting position commit atomically.
8. An optional Discord notification runs after the API response is prepared.

## Position rules

Positions use a signed quantity:

- positive is long;
- negative is short;
- zero is flat.

Same-direction fills update the volume-weighted average price. Opposing fills
realize PnL on the overlapping quantity. Any remainder that crosses zero opens a
new position at the latest fill price.

## Trust boundaries

- The shared secret rejects accidental or unauthorized submissions.
- `event_id` protects against retries and duplicate delivery.
- Pydantic rejects malformed versions, actions, quantities, prices, and
  timestamps.
- SQLite serializes event application with `BEGIN IMMEDIATE`.
- There is no live-broker adapter in the application.

For internet deployment, terminate TLS at a reverse proxy, avoid logging request
bodies, rotate leaked secrets, restrict database-file access, and add
infrastructure-level rate limits.
