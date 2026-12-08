# BTC Ledger — Confirmed-Trend Trader with Drawdown Guard

[![make.fun · u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![rank](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/msgoone/btc-ledger-trend-guard/rank.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)
[![reward](https://make.fun/badge/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4/msgoone/btc-ledger-trend-guard/reward.svg)](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4?utm_source=github&utm_medium=readme&utm_campaign=u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4)

A trading bot for the [make.fun BTC Ledger bounty](https://make.fun/bounty/u-elha-btc-ledger-trade-14-assets-keep-the-most-2f05f6c4) (trade ETH, SOL, RAY
against BTC on 15-minute candles, start 1.0 BTC, 0.3% fee per trade).

## Strategy

The kit's momentum baseline trades on a single candle, so it whipsaws in
chop: on the kit dev dataset it finished at 0.8141 BTC with a 19.15% worst
drawdown (score 0.6582) over 380 trades.

This bot instead:

- **Buys only on a confirmed trend** — short MA(4) above long MA(12) of
  closes, with the spread wider than 0.3% (chop filter).
- **Sizes 20% of holdings**, 40% when the trend spread tops 2%.
- **Sells 100%** when MA(4) crosses back below MA(12).
- **Guards the score** — if holdings fall more than 5% under their peak,
  it sells everything and stops buying until the spread tops 1% again.
- **Tracks its own ledger** exactly like the replay (fills at the next
  candle's open, 0.3% fee, integer pBTC math), so decisions use real
  holdings.

Backtest on the kit dev dataset (288 steps): **final 0.9781 BTC, worst
drawdown 4.34%, score 0.9356, 52 trades** — vs momentum's 0.6582.

## Run

```sh
python3 -P -s main.py  # reads candle lines on stdin, writes decisions on stdout
```

Protocol: one JSON candle line in, one JSON decision out
(`{"action":"hold"}` / `{"action":"buy","pct":N}` /
`{"action":"sell","pct":N}`, N a whole number 20–100), until stdin ends.
Standard library only.

## License

MIT
