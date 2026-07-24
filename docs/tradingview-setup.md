# TradingView setup

## 1. Add the strategy

1. Open TradingView's Pine Editor.
2. Copy either `pine/pineflow_orb_strategy.pine` or
   `pine/pineflow_ict_fvg_strategy.pine` into the editor.
3. Save it and choose **Add to chart**.
4. Use a standard candlestick chart.
5. Keep confirmation timeframes higher than the chart timeframe. Run the ICT
   strategy specifically on a one-minute chart. The scripts intentionally stop
   with a runtime error when these invariants are violated.

The default sessions use `America/New_York`. Adjust the opening range, trading
session, and timezone together for the market being tested.

## 2. Review strategy properties

The source sets example values for:

- initial capital: USD 100,000;
- commission: 0.05%;
- slippage: one tick;
- order processing: bar close;
- pyramiding: disabled.

These are demonstration defaults. Change them to match the instrument and venue
before evaluating results.

## 3. Create the order-fill alert

1. Select **Create Alert**.
2. Choose the active PineFlow strategy as the condition.
3. Select **Order fills only**.
4. Set the webhook URL to:

   ```text
   https://YOUR_HOST/api/v1/webhooks/tradingview
   ```

5. The message field is populated by `//@strategy_alert_message`.
6. Replace only `REPLACE_ME` with the same value as
   `PINEFLOW_WEBHOOK_SECRET`.
7. Save the alert.

The message uses TradingView placeholders for order ID, action, contracts,
fill price, ticker, interval, and timestamp. The backend treats the
`event_id` as an idempotency key.

TradingView snapshots the script and inputs when an alert is created. Delete and
recreate the alert after changing strategy code or settings.

## 4. Verify safely

Before exposing the endpoint publicly:

1. Replay `examples/sample-alert.json` against a local instance.
2. Confirm duplicate submissions do not change the position.
3. Check `/api/v1/events` and `/api/v1/positions`.
4. Use a long random secret and HTTPS at the public edge.
5. Keep `PINEFLOW_EXECUTION_MODE=paper`.

## Signal timing and repainting

Entry conditions require `barstate.isconfirmed`, so entries wait for the chart
bar to close. Higher-timeframe requests use previous completed values with
`lookahead = barmerge.lookahead_on`; they do not consume unfinished
higher-timeframe bars.

The live bar can still visually move before it closes, and market-data revisions
can alter historical datasets. The strategy does not claim that all differences
between historical and live conditions are avoidable.
