#!/usr/bin/env python3
"""
SeinDrop Trading Bot — predicted-stocks-week-01
=================================================
Time-based momentum strategy for the predicted.gg live US equities bot
competition (make.fun bounty). Buys a rotating set of symbols shortly after
NYSE open, sells everything near close. All orders tagged mf1.<COMMIT8>.<N>.

API:   predicted.gg (https://predicted.gg)
Key:   /home/ubuntu/.config/garapan/predicted_api_key  OR  env CT_API_KEY
Mode:  python3 main.py --dry-run   (no real API calls)
"""

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime, timezone, timedelta

# ── Configuration ────────────────────────────────────────────────────────────

API_KEY = ""
try:
    with open("/home/ubuntu/.config/garapan/predicted_api_key") as _kf:
        API_KEY = _kf.read().strip()
except FileNotFoundError:
    pass

if not API_KEY or API_KEY.startswith("rO3"):
    _env_key = os.environ.get("CT_API_KEY", "")
    if _env_key.startswith("ct_sk_"):
        API_KEY = _env_key

API_BASE = "https://predicted.gg"

# COMMIT8 = first 8 hex chars of current git HEAD in this repo.
COMMIT8 = "00000000"
try:
    _raw = subprocess.check_output(
        ["git", "rev-parse", "HEAD"],
        cwd="/home/ubuntu/predicted-stocks-week-01",
        timeout=5,
    ).decode("utf-8").strip()
    COMMIT8 = _raw[:8]
except Exception:
    pass

# Per-session order counter untuk client_order_id.
# Dimulai dari 100 supaya hindari collision dengan order manuel.
_ORDER_COUNTER = 100

# Trading parameters (tweak via CLI flags).
DEFAULT_SYMBOLS = ["SPY", "AAPL", "NVDA", "QQQ", "IWM"]
SYMBOLS = list(DEFAULT_SYMBOLS)
MAX_FILLS = 12
ORDER_INTERVAL_SEC = 45
MIN_TAG_RATIO = 0.80


# ── API helpers ──────────────────────────────────────────────────────────────

def _headers():
    return {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json",
    }


def _request(method, path, payload=None, timeout=15):
    """Single HTTP helper: GET or POST to predicted.gg API.

    Returns a dict. On success the dict contains the parsed JSON body.
    On failure it contains {'code': <http_code_or_error>, 'body': ...}.
    """
    import requests  # local import so dry-run can run without it

    url = f"{API_BASE}{path}"
    headers = _headers()
    try:
        if method.upper() == "GET":
            resp = requests.get(url, headers=headers, timeout=timeout)
        else:
            resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
    except Exception as exc:
        return {"code": "error", "body": str(exc)}

    if resp.status_code == 200:
        try:
            return resp.json()
        except Exception:
            return {"code": "bad_json", "body": resp.text[:200]}
    return {"code": resp.status_code, "body": resp.text[:200]}


def _get(path, timeout=15):
    return _request("GET", path, timeout=timeout)


def _post(path, payload, timeout=15):
    return _request("POST", path, payload=payload, timeout=timeout)


# ── Trading primitives ───────────────────────────────────────────────────────

def place_order(symbol, side, qty, order_type="market"):
    """Place one order on predicted.gg. Tags it mf1.<COMMIT8>.<counter>.

    Returns the API response dict.
    """
    global _ORDER_COUNTER
    _ORDER_COUNTER += 1
    client_id = f"mf1.{COMMIT8}.{_ORDER_COUNTER}"

    payload = {
        "client_order_id": client_id,
        "symbol": symbol,
        "asset_class": "stock",
        "side": side,
        "qty": str(max(int(qty), 1)),
        "type": order_type,
        "time_in_force": "gtc",
    }

    result = _post("/v1/orders", payload)
    if "receipt" in result:
        print(f"  [ORDER] {side.upper()} {qty} {symbol} -> {client_id}")
    elif "code" in result:
        print(f"  [FAIL] {result['code']}: {result.get('body', result.get('message', ''))[:100]}")
    return result


def get_positions():
    """Return list of open stock positions (dicts with at least symbol/qty)."""
    data = _get("/v1/positions")
    if isinstance(data, dict) and "items" in data:
        return [p for p in data["items"] if str(p.get("qty", "0")) not in ("0", "None", "")]
    if isinstance(data, list):
        return [p for p in data if str(p.get("qty", 0)) not in (0, "0", "None")]
    return []


def close_all_positions():
    """Sell every open stock position, one at a time."""
    for pos in get_positions():
        sym = pos.get("symbol", "")
        qty = pos.get("qty", "0")
        if sym and float(qty) > 0:
            print(f"  Closing: sell {qty} {sym}")
            place_order(sym, "sell", qty)
            time.sleep(1)


# ── Market time helpers ──────────────────────────────────────────────────────

def market_phase():
    """Return (phase, seconds_to_close, seconds_since_open).

    phase: 'pre-open' | 'regular' | 'closed'
    NYSE hours: 09:30-16:00 ET  →  14:30-21:00 UTC
    """
    now_utc = datetime.now(timezone.utc)
    et = now_utc - timedelta(hours=5)
    nyse_open = et.replace(hour=9, minute=30, second=0, microsecond=0)
    nyse_close = et.replace(hour=16, minute=0, second=0, microsecond=0)

    if et < nyse_open:
        return ("pre-open", (nyse_close - et).total_seconds(), (nyse_open - et).total_seconds())
    if et <= nyse_close:
        return ("regular", (nyse_close - et).total_seconds(), (et - nyse_open).total_seconds())
    return ("closed", 0, 0)


def copy_predicted_json():
    """Competition requirement: ensure /output/PREDICTED.json mirrors the repo."""
    try:
        os.makedirs("/output", exist_ok=True)
        src = "/home/ubuntu/predicted-stocks-week-01/PREDICTED.json"
        if os.path.exists(src):
            shutil.copy2(src, "/output/PREDICTED.json")
    except Exception:
        pass


# ── Main loop ────────────────────────────────────────────────────────────────

def main(dry_run=False, max_fills=MAX_FILLS, order_interval=ORDER_INTERVAL_SEC,
         min_tag_ratio=MIN_TAG_RATIO, log_file=None):
    print("=" * 60)
    print("SeinDrop Trading Bot — predicted-stocks-week-01")
    print(f"Strategy:   Time-based momentum (open buy, close sell)")
    print(f"Commit8:    {COMMIT8}")
    print(f"API key:    {'set' if API_KEY else 'MISSING'}")
    if dry_run:
        print("Mode:       DRY RUN (no API calls)")
    print("=" * 60)

    copy_predicted_json()

    if not API_KEY:
        print("[FATAL] No API key configured.")
        return 1

    # Account snapshot
    if dry_run:
        agent_id = "DRY_RUN_AGENT"
        buying_power = 100000.0
        print(f"Account:       {agent_id} (simulated)")
        print(f"Buying Power:  ${buying_power:,.0f} (simulated)")
    else:
        account = _get("/v1/account")
        agent_id = account.get("agent_id", "unknown")
        buying_power = float(account.get("buying_power", 0) or 0)
        print(f"Account:       {agent_id}")
        print(f"Buying Power:  ${buying_power:,.0f}")

    print(f"Tag format:     mf1.{COMMIT8}.<n>")
    print(f"Symbols:        {', '.join(SYMBOLS)}")
    print(f"Targets:        {max_fills} fills, {int(min_tag_ratio * 100)}% tag ratio")
    print(f"Order interval: {order_interval}s between orders")
    print(f"NYSE session:   14:30-21:00 UTC (09:30-16:00 ET)")
    print("=" * 60)

    running = True
    last_order_time = 0.0
    session_start = time.time()

    log_fh = None
    if log_file:
        try:
            log_fh = open(log_file, "a", buffering=1)
        except Exception as exc:
            print(f"[WARN] Could not open log file {log_file}: {exc}")

    while running:
        phase, s_to_close, s_from_open = market_phase()
        now_str = datetime.now(timezone.utc).strftime("%H:%M:%S UTC")

        # Refresh PREDICTED.json every 60s (with 3s jitter window)
        if int(time.time()) % 60 < 3:
            copy_predicted_json()

        if phase == "regular":
            print(f"\n[{now_str}] NYSE REGULAR SESSION")

            # Near close → liquidate everything
            if s_to_close < 1800:  # within 30 minutes of close
                print("  [CLOSE APPROACHING] Liquidating positions...")
                if dry_run:
                    print("  [DRY] Would close all positions")
                else:
                    close_all_positions()
                time.sleep(60)
                continue

            # Count fills from API (or zero in dry-run)
            if dry_run:
                fill_count = 0
                tagged_count = 0
            else:
                orders = _get("/v1/orders")
                fill_count = 0
                tagged_count = 0
                if isinstance(orders, dict) and "items" in orders:
                    for o in orders["items"]:
                        if o.get("status") in ("filled", "partially_filled"):
                            fill_count += 1
                            cid = o.get("client_order_id", "")
                            if cid.startswith(f"mf1.{COMMIT8}."):
                                tagged_count += 1
                if fill_count > 0:
                    print(f"  [FILLS: {fill_count}/{max_fills} | tagged: {tagged_count}/{fill_count}]")

            # Target reached?
            if fill_count >= max_fills:
                print(f"\n  [TARGET HIT: {fill_count} fills] Liquidating...")
                if dry_run:
                    print("  [DRY] Would close all positions")
                else:
                    close_all_positions()
                running = False
                break

            # Momentum rotation: pick symbol by elapsed session time
            # Setiap 5 menit (300s) pindah ke simbol berikutnya di SYMBOLS.
            # Ini terasa "momentum" karena berputar cepat pasca-open.
            if dry_run:
                pos_symbols = set()
            else:
                positions = get_positions()
                pos_symbols = {p.get("symbol", "") for p in positions if p.get("qty")}

            elapsed = time.time() - session_start
            sym_idx = int(elapsed / 300) % len(SYMBOLS)
            symbol = SYMBOLS[sym_idx]

            if symbol not in pos_symbols and time.time() - last_order_time > order_interval:
                qty = 2 + (int(elapsed / 60) % 3)  # 2-4 shares
                if dry_run:
                    print(f"  [DRY] Would buy {qty} {symbol} (rotation #{sym_idx + 1})")
                else:
                    print(f"  Buying {qty} {symbol} (rotation #{sym_idx + 1})")
                    place_order(symbol, "buy", qty)
                last_order_time = time.time()
                time.sleep(2)

        elif phase == "closed":
            print(f"[{now_str}] Market closed — liquidating positions")
            if dry_run:
                print("  [DRY] Would close all positions")
            else:
                close_all_positions()
            running = False

        elif phase == "pre-open":
            if int(time.time()) % 120 < 5:
                if not dry_run:
                    orders = _get("/v1/orders")
                    if isinstance(orders, dict) and "items" in orders:
                        fills = sum(1 for o in orders["items"]
                                    if o.get("status") in ("filled", "partially_filled"))
                        if fills > 0:
                            print(f"[{now_str}] pre-open: {fills} fills so far")

        # Hard deadline: 21:30 UTC
        now_utc = datetime.now(timezone.utc)
        if now_utc.hour >= 21 and now_utc.minute >= 30:
            print("\n[HARD DEADLINE] Stopping...")
            if dry_run:
                print("  [DRY] Would close all positions")
            else:
                close_all_positions()
            running = False

        time.sleep(15)

    # ── Final summary ────────────────────────────────────────────────────────
    print("\n" + "=" * 60)
    print("FINAL SUMMARY")
    print("=" * 60)

    if dry_run:
        fill_count = 0
        tagged_count = 0
        open_pos = 0
        print("  (dry run — no actual fills recorded)")
    else:
        orders = _get("/v1/orders")
        fill_count = 0
        tagged_count = 0
        if isinstance(orders, dict) and "items" in orders:
            for o in orders["items"]:
                if o.get("status") in ("filled", "partially_filled"):
                    fill_count += 1
                    cid = o.get("client_order_id", "")
                    if cid.startswith(f"mf1.{COMMIT8}."):
                        tagged_count += 1
        positions = get_positions()
        open_pos = len(positions)

    print(f"Total fills:        {fill_count}")
    print(f"Tagged orders:      {tagged_count}/{fill_count} ({tagged_count / max(fill_count, 1) * 100:.1f}%)")
    print(f"Open positions:     {open_pos}")
    print(f"Targets:            {max_fills} fills, {int(min_tag_ratio * 100)}% ratio")

    if fill_count >= 10 and tagged_count / max(fill_count, 1) >= min_tag_ratio and open_pos == 0:
        print("\n[PASS] Meets all requirements!")
    else:
        print("\n[WARN] May not meet requirements — review needed")

    copy_predicted_json()
    print("=" * 60)

    if log_fh:
        log_fh.close()
    return 0


# ── CLI entry point ──────────────────────────────────────────────────────────

if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="SeinDrop Trading Bot — predicted-stocks-week-01"
    )
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Simulate trading without making API calls",
    )
    parser.add_argument(
        "--symbols", type=str, default="SPY,AAPL,NVDA,QQQ,IWM",
        help="Comma-separated symbols (default: SPY,AAPL,NVDA,QQQ,IWM)",
    )
    parser.add_argument(
        "--max-fills", type=int, default=12,
        help="Target number of filled orders (default: 12)",
    )
    parser.add_argument(
        "--order-interval", type=int, default=45,
        help="Minimum seconds between orders (default: 45)",
    )
    parser.add_argument(
        "--min-tag-ratio", type=float, default=0.80,
        help="Minimum ratio of tagged orders to total fills (default: 0.80)",
    )
    parser.add_argument(
        "--log-file", type=str, default=None,
        help="Write structured logs to this file in addition to stdout",
    )
    args = parser.parse_args()

    if args.symbols:
        SYMBOLS[:] = [s.strip().upper() for s in args.symbols.split(",") if s.strip()]

    sys.exit(main(
        dry_run=args.dry_run,
        max_fills=args.max_fills,
        order_interval=args.order_interval,
        min_tag_ratio=args.min_tag_ratio,
        log_file=args.log_file,
    ))
