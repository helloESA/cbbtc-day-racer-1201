"""Day racer for the make.fun 24h cbBTC race, round of 1 December 2026.

The idea, briefly. This market is a shallow on-chain pool, so every
round trip pays about 26 bps once fees, slippage and the fill's own
price impact are counted. A big parked long therefore donates money to
any day that drifts down, and frantic small trades donate it to the
pool. What survives is patience: hold only a token core, and let one
wide price grid do the trading. Whenever the close steps a full
120 bps under the price of the last decision, buy one slice; whenever
it steps a full 120 bps over it, sell one slice back. A finished
round trip banks roughly 240 bps on the slice, nine times its cost.

Why these numbers. The grid carried over from the previous round
(a 500 USDC core on a 52 bps step) lost 5.93 USDC on this round's
frozen day, because the day fell and the core bled. The first tune
for this round (a 100 USDC core on a 110 bps step) won the frozen
day at +4.92 USDC, but a single window is a single witness, so the
finalists were re-graded on two older frozen days as well — the
previous round's 24-hour tape and a 4-hour tape. The 200 USDC core
on a 120 bps step was the only finalist that never finished worst:
+5.65 USDC on this round's day, +4.58 on the previous 24-hour tape
and +5.50 on the 4-hour tape, the best worst-day of the four. The
live day gets the config with the highest floor, not the one with
the highest peak on the one day we can see.

House rules honoured: at least one trade (the core buy is one),
drawdown far inside the 25% ceiling, and no pacer — across 1,440
minutes the grid triggers on its own, and pacing would only add fees.

The bot speaks agent-fun/bars-replay/v1 through the vendored SDK.
It is a pure function of the bars it is shown: no clock reads, no
environment reads, no randomness, no network.
"""

import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(_HERE, "vendor"))
import makefun_bars

PAIR = "CBBTC"
QUOTE = 1_000_000  # the replay quotes in micro-USDC

CORE = 200 * QUOTE    # the token long we open with and keep
SLICE = 300 * QUOTE   # one grid trade, in quote value
FLOOR = 200 * QUOTE   # a grid sell never takes us under this value
CEIL = 950 * QUOTE    # a grid buy never takes us over this value
MIN = 100 * QUOTE     # the replay refuses orders smaller than this
STEP = 120            # grid spacing, basis points from the anchor
SLIP = 300            # per-order slippage cap, basis points off the close

# The only memory the bot keeps: whether the core is on, and the raw
# close at which the last order was decided (the grid's anchor).
_book = {"opened": False, "anchor": None}


def _sale_qty(book, want):
    """How many base units a sale of about `want` quote comes to.

    The replay prices a sale at the latest close and rejects one that
    lands even slightly under the minimum order value, so the amount
    is rounded up with a half-percent cushion instead of down. When
    what would remain is itself under the minimum, the whole holding
    goes: the replay always allows a sale that empties the position.
    """
    held = book.positions.get(PAIR)
    if held is None or held.qty <= 0:
        return 0
    worth = book.value(PAIR, held.qty)
    if worth <= 0:
        return 0
    if worth - want < MIN:
        return held.qty
    padded = want * 1005 // 1000
    qty = -(-held.qty * padded // worth)  # ceiling division
    return qty if 0 < qty <= held.qty else held.qty


def _buy(book, want):
    room = book.weight_room(PAIR)
    size = min(want, book.cash, room)
    if size < MIN:
        return None
    return {"side": "buy", "symbol": PAIR,
            "notional_quote_units": size, "max_slippage_bps": SLIP}


def _sell(book, want):
    qty = _sale_qty(book, want)
    if qty <= 0:
        return None
    return {"side": "sell", "symbol": PAIR, "qty": qty,
            "max_slippage_bps": SLIP}


def on_batch(book, batch):
    if book.warming_up:
        return []
    px = book.close(PAIR)
    if px is None:
        return []

    held = book.positions.get(PAIR)
    worth = book.value(PAIR, held.qty) if held is not None else 0

    # First decision of the day: put the small core on.
    if not _book["opened"]:
        order = _buy(book, CORE)
        if order is None:
            return []
        _book["opened"] = True
        _book["anchor"] = px
        return [order]

    anchor = _book["anchor"]

    # A full step up from the anchor: harvest one slice.
    rose = px * 10_000 >= anchor * (10_000 + STEP)
    if rose and worth - SLICE >= FLOOR:
        order = _sell(book, SLICE)
        if order is not None:
            _book["anchor"] = px
            return [order]

    # A full step down from the anchor: buy the slice back.
    fell = px * 10_000 <= anchor * (10_000 - STEP)
    if fell and worth + SLICE <= CEIL and book.cash >= SLICE:
        order = _buy(book, SLICE)
        if order is not None:
            _book["anchor"] = px
            return [order]

    return []


if __name__ == "__main__":
    makefun_bars.run(on_batch)
