"""BTC Ledger bot: confirmed-trend trader with a drawdown guard.

Design (QC'd before build): the kit's momentum baseline trades on one
candle only, so it whipsaws in chop and never protects the score. This bot
- buys only on a confirmed trend: short MA(4) above long MA(12) of closes,
  with the spread wider than 0.3% (chop filter);
- sizes 20% of holdings, 40% when the trend spread tops 2%;
- sells 100% when MA(4) crosses back below MA(12);
- guards the score: if total holdings fall more than 5% under their peak,
  it sells everything and stops buying until the trend is clearly up again.

It tracks its own ledger exactly like the replay does (fills at the next
candle's open, 0.3% fee, integer pBTC math), so its decisions use its real
holdings, not a guess. Standard library only. Protocol: one JSON line in,
one JSON decision out, until stdin ends.
"""
import json
import sys

STEP_MS = 15 * 60_000
FEE_NUM = 9970
FEE_DEN = 10000
SCALE = 10 ** 12

SHORT_N = 4
LONG_N = 12
CHOP_BPS = 30          # 0.3% minimum trend spread to buy
STRONG_BPS = 200       # 2% spread -> bigger size
BUY_PCT = 20
BUY_PCT_STRONG = 40
SELL_PCT = 100
GUARD_BPS = 500        # 5% drawdown from peak -> sell all, pause buys
REARM_BPS = 100        # re-arm buying only when spread tops 1% again

HOLD = {"action": "hold"}


class Ledger:
    """Own holdings, mirrored from the replay rules."""

    def __init__(self):
        self.btc = SCALE  # 1.0 BTC in pBTC
        self.qty = {}     # asset -> quantity in 1e-12 units
        self.pending = {}  # asset -> (side, t, spend_or_qty)
        self.closes = {}  # asset -> latest close (pBTC per unit)

    def settle(self, asset, t, open_):
        """A pending order fills at this candle's open, only on the next step."""
        p = self.pending.pop(asset, None)
        if p is None or t != p[1] + STEP_MS:
            return
        side, _, amount = p
        if side == "buy":
            spend = amount
            if spend > self.btc:
                return
            qty = (spend * FEE_NUM // FEE_DEN) * SCALE // open_
            if qty <= 0:
                return
            self.btc -= spend
            self.qty[asset] = self.qty.get(asset, 0) + qty
        else:
            qty = amount
            held = self.qty.get(asset, 0)
            if held <= 0:
                return
            qty = min(qty, held)
            proceeds = (qty * open_ // SCALE) * FEE_NUM // FEE_DEN
            self.btc += proceeds
            self.qty[asset] = held - qty

    def holdings(self):
        """Total holdings E in pBTC: BTC balance + positions at latest close."""
        total = self.btc
        for asset, q in self.qty.items():
            if q > 0 and asset in self.closes:
                total += q * self.closes[asset] // SCALE
        return total


class AssetView:
    def __init__(self):
        self.closes = []  # last LONG_N closes, ints
        self.held = False

    def update(self, close):
        self.closes.append(close)
        if len(self.closes) > LONG_N:
            self.closes.pop(0)

    def spread_bps(self):
        """(MA4 - MA12) / MA12 in basis points, or None without enough data."""
        if len(self.closes) < LONG_N:
            return None
        short = sum(self.closes[-SHORT_N:]) // SHORT_N
        long_ = sum(self.closes) // LONG_N
        if long_ <= 0:
            return None
        return (short - long_) * 10000 // long_


LEDGER = Ledger()
VIEWS = {}
PEAK = SCALE
GUARD_ON = False


def decide(line):
    global PEAK, GUARD_ON
    try:
        c = json.loads(line)
    except (ValueError, RecursionError):
        return HOLD
    if not isinstance(c, dict):
        return HOLD
    asset, t = c.get("asset"), c.get("t")
    open_, close = c.get("open"), c.get("close")
    if not isinstance(asset, str) or type(t) is not int:
        return HOLD
    if not (isinstance(open_, str) and open_.isdigit()
            and isinstance(close, str) and close.isdigit()):
        return HOLD
    if len(open_) > 20 or len(close) > 20:
        return HOLD
    o, k = int(open_), int(close)
    if o <= 0 or k <= 0:
        return HOLD

    LEDGER.settle(asset, t, o)
    LEDGER.closes[asset] = k
    view = VIEWS.setdefault(asset, AssetView())
    view.update(k)
    view.held = LEDGER.qty.get(asset, 0) > 0

    e = LEDGER.holdings()
    if e > PEAK:
        PEAK = e
    # Drawdown guard: peak-to-current fall over 5% -> sell everything, pause.
    if PEAK > 0 and (PEAK - e) * 10000 // PEAK >= GUARD_BPS:
        GUARD_ON = True
    if GUARD_ON and view.held:
        return {"action": "sell", "pct": SELL_PCT}
    spread = view.spread_bps()
    if spread is None:
        return HOLD
    if GUARD_ON:
        if spread >= REARM_BPS:
            GUARD_ON = False
        else:
            return HOLD
    if spread > CHOP_BPS and not view.held:
        pct = BUY_PCT_STRONG if spread >= STRONG_BPS else BUY_PCT
        spend = e * pct // 100
        reserved = sum(a for s, _, a in LEDGER.pending.values() if s == "buy")
        if spend > LEDGER.btc - reserved:
            return HOLD
        LEDGER.pending[asset] = ("buy", t, spend)
        return {"action": "buy", "pct": pct}
    if spread < 0 and view.held:
        qty = LEDGER.qty.get(asset, 0)
        if qty <= 0:
            return HOLD
        LEDGER.pending[asset] = ("sell", t, qty)
        return {"action": "sell", "pct": SELL_PCT}
    return HOLD


def main():
    src = sys.stdin.buffer
    out = sys.stdout
    while True:
        raw = src.readline()
        if not raw:
            return
        line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
        out.write(json.dumps(decide(line), separators=(",", ":")) + "\n")
        out.flush()


main()
