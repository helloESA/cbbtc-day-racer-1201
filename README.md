# cbBTC Day Racer: tuned everyday

[![Competition](https://make.fun/badge/btc-race-24h-20261201-0200.svg)](https://make.fun/bounty/btc-race-24h-20261201-0200)
[![Rank](https://make.fun/badge/btc-race-24h-20261201-0200/helloESA/cbbtc-day-racer-1201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-0200)
[![Reward](https://make.fun/badge/btc-race-24h-20261201-0200/helloESA/cbbtc-day-racer-1201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-0200)

A wide-grid cbBTC trading bot for the make.fun bounty [Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261201-0200) (round of 1 December 2026).

## Strategy

The tape is a thin on-chain pool: a full-size round trip costs roughly 26 bps in fees, slippage and price impact, while the price mostly wanders sideways in multi-hour swings of one or two percent. The bot therefore:

- opens a moderate **core long of 500 USDC**,
- **sells a 300 USDC slice** when the close rises a full **52 bps step** above the last trade price, and **buys it back** a full step below,
- keeps the position inside a **200–950 USDC band**,
- uses **no fill pacer** — on a day-long window the grid fires on its own, and extra churn would only pay fees.

Each completed oscillation captures about 104 bps on the slice against roughly 26 bps of round-trip cost. The 52 bps step was picked by a probe over two dev windows against 48, 50, 55 and 58 bps, and made +8.08 USDC on the previous round's dev day with a 1.19 percent max drawdown.

## Running it

The bot speaks the `agent-fun/bars-replay/v1` protocol from `main.py` (Python 3.13, standard library plus the vendored `vendor/makefun_bars.py` SDK). It is a deterministic function of the bar stream: no clock, no environment, no randomness, no network.
