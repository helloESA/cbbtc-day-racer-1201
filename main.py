"""cbBTC day-race bot for make.fun bounty btc-race-24h-20261201-0200.

Strategy, in one paragraph: over a 24-hour window the tape is a thin
on-chain pool where a full-size round trip costs roughly 26 bps in fees,
slippage and price impact, while the price mostly wanders sideways in
multi-hour swings of one or two percent. Chasing one-minute moves or
holding a large static long both bleed to those costs, so this bot keeps
a moderate core long (500 USDC) and harvests the swings with a wide
reference-price grid: sell a 300 USDC slice when the close rises a full
52 bps step above the last trade price, buy it back a full step below,
keeping the position between 200 and 950 USDC. Each completed
oscillation captures about 104 bps on the slice against roughly 26 bps
of round-trip cost. The race guardrail asks for only one trade and a
drawdown under 25 percent, so there is deliberately no fill pacer: on a
day-long window the grid fires on its own, and extra churn would only
pay fees. A tighter 20 bps version of this grid lost money on a dev
window; the wide grid at a 52 bps step made +8.08 USDC on the previous
round's dev day with a 1.19 percent max drawdown, and a step probe over
two windows picked 52 over 48, 50, 55 and 58, which is why these
constants are what they are.

Protocol: agent-fun/bars-replay/v1. The harness sends a hello, then one
batch per bar; each batch carries the bar that just closed, the fills of
the orders decided on the previous batch, and the account. Orders
decided on a batch fill at the next bar's open. Everything is a
deterministic function of the bar stream: no clock, no environment, no
randomness.
"""

import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "vendor"))
import makefun_bars

SYMBOL = "CBBTC"

USDC = 1_000_000  # quote units per USDC (quote_scale 6)
CORE_Q = 500 * USDC        # opening long position
SLICE_Q = 300 * USDC       # grid trade size
LO_Q = 200 * USDC          # never grid-sell below this position value
HI_Q = 950 * USDC          # never grid-buy above this position value
MIN_Q = 100 * USDC         # the replay's minimum buy / sell value
STEP_BPS = 52              # grid step: 0.52 percent from the reference
# Slippage cap per order, measured from the latest close: a 300 USDC
# fill moves its own price only about 5 bps against the frozen depth,
# plus the modelled 2 bps, so 300 bps never binds in normal tape; it
# exists to refuse a fill only if the open gaps freakishly far from the
# close the decision was made on.
MAX_SLIPPAGE_BPS = 300

_state = {
    "started": False,
    "ref": None,        # raw close (int) at the last trade decision
}


def _sell_qty(state, want_q):
    """Base-unit qty for a sell worth about want_q at the latest close.

    Returns 0 when there is nothing sensible to sell. The quantity is
    rounded UP with a small pad: the replay values a sell at the latest
    close and rejects one worth even a hair under the 100 USDC minimum
    (below_min_notional), which floor division would cause every time.
    A remainder under the minimum sell value is folded in: emptying a
    position is always allowed, so a tail smaller than the minimum goes
    with the slice.
    """
    held = state.positions.get(SYMBOL)
    if held is None or held.qty <= 0:
        return 0
    pos_q = state.value(SYMBOL, held.qty)
    if pos_q <= 0:
        return 0
    if pos_q - want_q < MIN_Q:
        return held.qty
    target_q = want_q * 1005 // 1000
    qty = -(-held.qty * target_q // pos_q)  # ceiling division
    return qty if 0 < qty <= held.qty else held.qty


def _buy_order(state, want_q):
    room = state.weight_room(SYMBOL)
    notional = min(want_q, state.cash, room)
    if notional < MIN_Q:
        return None
    return {"side": "buy", "symbol": SYMBOL,
            "notional_quote_units": notional,
            "max_slippage_bps": MAX_SLIPPAGE_BPS}


def _sell_order(state, want_q):
    qty = _sell_qty(state, want_q)
    if qty <= 0:
        return None
    return {"side": "sell", "symbol": SYMBOL, "qty": qty,
            "max_slippage_bps": MAX_SLIPPAGE_BPS}


def on_batch(state, batch):
    if state.warming_up:
        return []
    close = state.close(SYMBOL)
    if close is None:
        return []

    held = state.positions.get(SYMBOL)
    pos_q = state.value(SYMBOL, held.qty) if held is not None else 0

    # Opening trade: take the core long position.
    if not _state["started"]:
        order = _buy_order(state, CORE_Q)
        if order is None:
            return []
        _state["started"] = True
        _state["ref"] = close
        return [order]

    ref = _state["ref"]

    # Grid sell: the close is a full step above the reference.
    if close * 10_000 >= ref * (10_000 + STEP_BPS) and pos_q - SLICE_Q >= LO_Q:
        order = _sell_order(state, SLICE_Q)
        if order is not None:
            _state["ref"] = close
            return [order]

    # Grid buy: the close is a full step below the reference.
    if (close * 10_000 <= ref * (10_000 - STEP_BPS)
            and pos_q + SLICE_Q <= HI_Q and state.cash >= SLICE_Q):
        order = _buy_order(state, SLICE_Q)
        if order is not None:
            _state["ref"] = close
            return [order]

    return []


if __name__ == "__main__":
    makefun_bars.run(on_batch)
