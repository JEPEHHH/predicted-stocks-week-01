# SeinDrop Trading Bot - predicted-stocks-week-01

Live US equities algorithmic trading bot for make.fun's "Race a live US equities bot on predicted.gg" bounty.

## Strategy

Time-based momentum trading:
- Buys SPY, AAPL, NVDA at NYSE market open
- Tags all orders with mf1.<commit8>.<n> format
- Runs during regular NYSE trading sessions (9:30-16:00 ET)

## Requirements

- Python 3.10+
- predicted.gg API key

## Run

```bash
python3 main.py
```

## Badges

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/JEPEHHH/predicted-stocks-week-01/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/JEPEHHH/predicted-stocks-week-01/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

## Links

- [make.fun bounty page](https://make.fun/bounty/predicted-stocks-week-01)
- [predicted.gg](https://predicted.gg)
