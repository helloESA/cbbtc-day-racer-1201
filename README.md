# cbBTC Day Racer: tuned everyday

[![Competition](https://make.fun/badge/btc-race-24h-20261201-0200.svg)](https://make.fun/bounty/btc-race-24h-20261201-0200)
[![Rank](https://make.fun/badge/btc-race-24h-20261201-0200/helloESA/cbbtc-day-racer-1201/rank.svg)](https://make.fun/bounty/btc-race-24h-20261201-0200)
[![Reward](https://make.fun/badge/btc-race-24h-20261201-0200/helloESA/cbbtc-day-racer-1201/reward.svg)](https://make.fun/bounty/btc-race-24h-20261201-0200)

A wide-grid cbBTC trading bot for the make.fun bounty [Race a BTC trading bot live for 24 hours](https://make.fun/bounty/btc-race-24h-20261201-0200) (round of 1 December 2026).

## Strategy

The tape is a thin on-chain pool: a full-size round trip costs roughly 26 bps in fees, slippage and price impact, while the price moves in multi-hour swings of one or two percent. A large static long bleeds to the trend whenever the day falls, so this round the bot:

- opens a small **core long of 100 USDC**,
- **buys a 300 USDC slice** when the close falls a full **110 bps step** below the last trade price, and **sells it back** a full step above,
- keeps the position inside a **200–950 USDC band**,
- uses **no fill pacer** — on a day-long window the grid fires on its own, and extra churn would only pay fees.

Each completed oscillation captures about 220 bps on the slice against roughly 26 bps of round-trip cost. The constants were re-probed on this round's dev window, which fell and chopped: the previous round's tune (500 core, 52 bps step) lost 5.93 USDC on it, while steps 90–130 at a 100 core all made money and 110 was best (+4.92 USDC, 1.43 percent max drawdown).

## Running it

The bot speaks the `agent-fun/bars-replay/v1` protocol from `main.py` (Python 3.13, standard library plus the vendored `vendor/makefun_bars.py` SDK). It is a deterministic function of the bar stream: no clock, no environment, no randomness, no network.
