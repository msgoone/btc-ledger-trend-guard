# Strategy

Confirmed-trend trading with a drawdown guard, on 15-minute candles for
ETH, SOL and RAY quoted in BTC.

## Signal

For each asset, keep the last 12 closes. Compare the short moving average
(4 closes) with the long moving average (12 closes):

- **Buy** when the short average is above the long average and the spread
  is wider than 0.3% — a confirmed trend, not one green candle and not
  chop. Size is 20% of total holdings, 40% when the spread tops 2%.
- **Sell 100%** when the short average crosses back below the long
  average — the trend that justified the position is gone.

## Drawdown guard

The score is final BTC times (1 − worst drawdown), so a deep dip costs
more than the BTC it loses. The bot tracks the peak of its holdings: if
holdings fall more than 5% under the peak, it sells every position and
stops buying until the trend spread tops 1% again.

## Ledger

The bot mirrors the replay's own books: fills at the next candle's open,
0.3% fee, integer pBTC math, pending buys reserved against the BTC
balance so it never asks for more than it holds. It never trades on a
price it has not seen, and it answers every line with exactly one
decision.

## Why this beats the momentum baseline

The kit baseline buys on any up candle and sells on any down candle, so
in sideways markets it trades constantly and pays the fee every time. On
the kit dev dataset (288 steps) the baseline finished at 0.8141 BTC with
a 19.15% worst drawdown (score 0.6582) over 380 trades; this bot finished
at 0.9781 BTC with a 4.34% worst drawdown (score 0.9356) over 52 trades.
