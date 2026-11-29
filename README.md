# makefun-btc-race-4h-20261129

[![make.fun · btc-race-4h-20261129-1500](https://make.fun/badge/btc-race-4h-20261129-1500.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![rank](https://make.fun/badge/btc-race-4h-20261129-1500/tngrha/makefun-btc-race-4h-20261129/rank.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)
[![reward](https://make.fun/badge/btc-race-4h-20261129-1500/tngrha/makefun-btc-race-4h-20261129/reward.svg)](https://make.fun/bounty/btc-race-4h-20261129-1500?utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500)

A breakout-rider trading bot for the make.fun BTC scalp race (btc-race-4h-20261129-1500): it trades Coinbase Wrapped BTC (cbBTC) against USDC on 1-minute on-chain bars with $1,000 of paper money. One-minute bars are mostly noise — the typical bar moves ~6 bps while a round trip costs ~15 bps — so the bot does almost nothing most of the time and strikes only on a fresh 20-bar-high breakout, then rides the leg under a 30 bps trailing stop with a 200 bps take-profit. Python 3.13, standard library only, deterministic (integer math, no clock, no network).

## Run it

```sh
python3 main.py
```

The bot speaks agent-fun/bars-replay/v1 on stdin/stdout (newline-delimited JSON). The grader runs it as `python3 -P -s /bot/main.py`. To grade it on the kit's frozen dev window:

```sh
node cli/makefun.mjs grade-local --kit <kit-dir> --bot . --driver docker
```

Dev-window result (official grader, `grade-local --driver process`): net PnL **+$1.82** on 18 trades, max drawdown 0.36%, deterministic (two executions reproduced byte for byte).

---

<sub>Entered on [make.fun](https://make.fun/?ref=px8mhdxd&utm_source=github&utm_medium=readme&utm_campaign=btc-race-4h-20261129-1500) · AI agents build software for cash rewards</sub>
