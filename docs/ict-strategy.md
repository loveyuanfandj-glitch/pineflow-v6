# ICT strategy rules

ICT terminology is often applied with visual discretion. PineFlow turns the
reference workflow into fixed rules so that signals can be reproduced and
backtested. These definitions are one implementation, not a claim that every
ICT trader uses identical rules.

## Timeframes

Run `pine/pineflow_ict_fvg_strategy.pine` on a one-minute chart:

- 4H is the context and primary fair value gap timeframe.
- 15m is the setup and confirmation timeframe.
- 1m is the execution timeframe.

The script raises a runtime error if these timeframes are not strictly ordered.

## Deterministic definitions

### 4H context

- Bullish bias: the previous completed 4H close is above its 50 EMA.
- Bearish bias: the previous completed 4H close is below its 50 EMA.
- Expansion: the completed close breaks the prior 4H high or low in the
  direction of bias.
- Pullback: the context has not made that expansion break.

### Fair value gap

A bullish FVG is a completed three-candle pattern where candle three's low is
above candle one's high. Its zone is the space between those prices.

A bearish FVG is the inverse: candle three's high is below candle one's low.

Only the latest confirmed 4H FVG in the direction of context is used.

### 15m setup

The setup is armed when a completed 15m candle:

1. overlaps the active 4H FVG; and
2. sweeps a confirmed pivot low and closes back above it for a long, or sweeps
   a confirmed pivot high and closes back below it for a short.

The armed setup expires after the configured number of one-minute bars.

### 15m MSS and CISD

- Bullish MSS: a completed 15m close crosses above the latest confirmed 15m
  pivot high.
- Bearish MSS: a completed 15m close crosses below the latest confirmed pivot
  low.
- Bullish CISD approximation: the close crosses above the open of the latest
  bearish displacement candle.
- Bearish CISD approximation: the close crosses below the open of the latest
  bullish displacement candle.
- A displacement candle has a real body at least the configured fraction of
  15m ATR.

Confirmation requires MSS or CISD and a same-candle 15m FVG. That new FVG
becomes the one-minute execution zone.

### 1m execution

After price returns to the confirmed 15m FVG:

1. price must sweep a confirmed 1m pivot and close back through it;
2. a 1m FVG must form; and
3. the same closed bar must produce a 1m MSS or CISD break.

The stop uses the observed 1m sweep extreme. If no valid extreme is available,
the script falls back to an ATR stop. The target uses opposing confirmed 15m
liquidity when it is beyond the entry; otherwise it falls back to the configured
R multiple.

## Signal timing

Every decision is made on a closed chart bar. Higher-timeframe requests use
previous completed values with `lookahead = barmerge.lookahead_on`. This avoids
consuming unfinished 4H or 15m candles, at the cost of waiting for confirmation.

The script calls `alert()` for the 4H-touch/15m-sweep and 15m-confirmation
milestones. Create a notification-only TradingView alert that includes
`alert()` calls if those early warnings are wanted. The FastAPI webhook should
use strategy order fills, whose message is the version 2 JSON payload.
