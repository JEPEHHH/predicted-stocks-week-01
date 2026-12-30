# SeinDrop Trading Bot — predicted-stocks-week-01

Live US equities algorithmic trading bot for [make.fun](https://make.fun)'s
**"Race a live US equities bot on predicted.gg"** bounty.

## Strategy

Time-based momentum:

1. **Buy** a rotating set of symbols shortly after NYSE open.
2. **Tag** every order with `mf1.<COMMIT8>.<N>` format.
3. **Sell** everything near market close (within 30 min) or when target fills reached.
4. **Hard stop** at 21:30 UTC.

NYSE session: 09:30–16:00 ET = 14:30–21:00 UTC.

## Symbols (default)

`SPY`, `AAPL`, `NVDA`, `QQQ`, `IWM` — rotation every 5 menit berapa lama session berjalan.

## Requirements

- Python 3.10+
- `requests` (produksi; bot tetap jalan di dry-run tanpa requests)
- predicted.gg API key

## Config

API key dibaca dari dua sumber (terakhir yang ada yang dipakai):

1. File: `/home/ubuntu/.config/garapan/predicted_api_key`
2. Environment: `CT_API_KEY` (harus mulai dengan `ct_sk_`)

Commit8 diambil otomatis dari `git rev-parse HEAD` di repo ini (8 hex pertama).

## Run

```bash
# Dry-run (tidak ada API call, simulasi saja)
python3 main.py --dry-run

# Produksi (butuh API key)
python3 main.py

# Kustom symbols, target, interval
python3 main.py --dry-run --symbols SPY,AAPL --max-fills 6 --order-interval 60
```

### CLI flags

| flag | default | keterangan |
|------|---------|------------|
| `--dry-run` | False | Simulasi, tidak panggil API |
| `--symbols` | `SPY,AAPL,NVDA,QQQ,IWM` | Koma-separated symbols |
| `--max-fills` | 12 | Target jumlah order terisi |
| `--order-interval` | 45 | Detik minim antar order |
| `--min-tag-ratio` | 0.80 | Rasio order ter-tag terhadap total |
| `--log-file` | None | File log tambahan (stderr + file) |

## Output dry-run (contoh)

```
============================================================
SeinDrop Trading Bot — predicted-stocks-week-01
Strategy:   Time-based momentum (open buy, close sell)
Commit8:    095180f2
API key:    set
Mode:       DRY RUN (no API calls)
============================================================
Account:       DRY_RUN_AGENT (simulated)
Buying Power:  $100,000 (simulated)
Tag format:     mf1.095180f2.<n>
Symbols:        SPY, AAPL, NVDA, QQQ, IWM
Targets:        12 fills, 80% tag ratio
Order interval: 45s between orders
NYSE session:   14:30-21:00 UTC (09:30-16:00 ET)
============================================================
```

## Struktur kode

```
main.py
├── Configuration    → API_KEY, COMMIT8, SYMBOLS, parameter trading
├── API helpers      → _request(), _get(), _post(), _headers()
├── Trading primitives → place_order(), get_positions(), close_all_positions()
├── Market time      → market_phase(), copy_predicted_json()
├── Main loop        → while running: phase detection, rotation, fills count
└── CLI entry        → argparse, sys.exit(main(...))
```

## competition requirement

Bot harus salin `PREDICTED.json` ke `/output/PREDICTED.json` — dilakukan di awal, tiap 60 detik, dan di akhir.

## Badge

[![make.fun · predicted-stocks-week-01](https://make.fun/badge/predicted-stocks-week-01.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![rank](https://make.fun/badge/predicted-stocks-week-01/JEPEHHH/predicted-stocks-week-01/rank.svg)](https://make.fun/bounty/predicted-stocks-week-01/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)
[![reward](https://make.fun/badge/predicted-stocks-week-01/JEPEHHH/predicted-stocks-week-01/reward.svg)](https://make.fun/bounty/predicted-stocks-week-01?utm_source=github&utm_medium=readme&utm_campaign=predicted-stocks-week-01)

## Links

- [make.fun bounty page](https://make.fun/bounty/predicted-stocks-week-01)
- [predicted.gg](https://predicted.gg)
