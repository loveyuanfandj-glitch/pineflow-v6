# Backtest methodology

A useful backtest documents its assumptions and failure modes. Do not select a
single profitable chart and present it as evidence that the strategy will make
money.

## Record for every result

- symbol and venue;
- standard chart type;
- chart timeframe and confirmation timeframe;
- test start and end dates;
- session and timezone;
- initial capital;
- commission and slippage;
- quantity step and contract point value;
- every strategy input;
- net profit, maximum drawdown, trade count, win rate, profit factor, and
  average trade;
- whether the range includes trending, ranging, and volatile regimes.

## Suggested validation sequence

1. **Development range:** implement and debug on one bounded interval.
2. **Out-of-sample range:** freeze parameters and test on a later unseen period.
3. **Cross-market check:** test the same logic on at least two unrelated symbols.
4. **Sensitivity check:** vary key inputs around the chosen values.
5. **Forward observation:** run alerts in paper mode without changing parameters.

## Known modeling limits

- A bar-based backtest does not know the exact intrabar price path unless lower
  timeframe information is available.
- Stop and target ordering can be ambiguous when both prices fall inside one bar.
- Commission, slippage, liquidity, spread, and rejected orders can differ from
  assumptions.
- Higher-timeframe confirmation deliberately waits for completed values and is
  therefore slower than a repainting live value.
- Opening-range behavior depends heavily on the venue's session and timezone.

Screenshots should include the symbol, timeframe, strategy name, and full
Strategy Tester date range. Export the trade list alongside important results so
future changes can be compared against the same evidence.
