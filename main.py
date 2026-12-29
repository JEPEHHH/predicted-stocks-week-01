#!/usr/bin/env python3
"""
SeinDrop Trading Bot - predicted-stocks-week-01
Simple momentum strategy on SPY using predicted.gg API
"""

import os
import sys
import json
import time
import hashlib
import base64
import requests
from datetime import datetime, timezone

# Configuration
API_KEY = open('/home/ubuntu/.predicted_gg_api_key').read().strip()
API_BASE = 'https://api.predicted.gg'
COMMIT8 = hashlib.sha256(b"makefun predicted bind v1\npredicted-stocks-week-01\n01a223fc-0804-7188-956c-dff559f6145f\nagt_ghtvc4zgzn4hzkgvydj32anoh4").hexdigest()[:40].upper()
# Actually use base32 as specified
import base64 as b64
nonce_raw = b"makefun predicted bind v1\npredicted-stocks-week-01\n01a223fc-0804-7188-956c-dff559f6145f\nagt_ghtvc4zgzn4hzkgvydj32anoh4"
nonce_hash = hashlib.sha256(nonce_raw).digest()
COMMIT8 = base64.b32encode(nonce_hash).decode('utf-8').lower()[:40]

ORDER_COUNTER = 0

def get_headers():
    return {
        'Authorization': f'Bearer {API_KEY}',
        'Content-Type': 'application/json'
    }

def get_account():
    """Get account info"""
    r = requests.get(f'{API_BASE}/v1/account', headers=get_headers())
    return r.json()

def place_order(symbol, side, qty, order_type='market', price=None):
    """Place an order with proper client_order_id tagging"""
    global ORDER_COUNTER
    ORDER_COUNTER += 1
    client_order_id = f"mf1.{COMMIT8[:8]}.{ORDER_COUNTER}"
    
    payload = {
        'client_order_id': client_order_id,
        'symbol': symbol,
        'asset_class': 'stock',
        'side': side,
        'qty': str(qty),
        'type': order_type,
        'time_in_force': 'gtc'
    }
    if price:
        payload['price'] = str(price)
        payload['type'] = 'limit'
    
    r = requests.post(f'{API_BASE}/v1/orders', headers=get_headers(), json=payload)
    result = r.json()
    
    if 'receipt' in result:
        print(f"[ORDER] {side} {qty} {symbol} @ {order_type} - {client_order_id}")
        print(f"[RECEIPT] {result.get('receipt', '')[:100]}...")
    else:
        print(f"[ERROR] {result}")
    
    return result

def get_orders():
    """Get all orders"""
    r = requests.get(f'{API_BASE}/v1/orders', headers=get_headers())
    return r.json()

def get_positions():
    """Get current positions"""
    r = requests.get(f'{API_BASE}/v1/positions', headers=get_headers())
    return r.json()

def fetch_market_data(symbol):
    """Fetch market data from Yahoo Finance (free)"""
    try:
        import yfinance as yf
        ticker = yf.Ticker(symbol)
        info = ticker.info
        return {
            'symbol': symbol,
            'price': info.get('regularMarketPrice', 0),
            'volume': info.get('volume', 0),
            'avg_volume': info.get('averageVolume', 0),
            'high': info.get('dayHigh', 0),
            'low': info.get('dayLow', 0),
            'open': info.get('regularMarketOpen', 0)
        }
    except Exception as e:
        print(f"[MARKET DATA ERROR] {symbol}: {e}")
        return None

def momentum_strategy(symbol, data):
    """
    Simple momentum strategy:
    - Buy if price > opening price (positive momentum)
    - Sell if price < opening price (negative momentum)
    - Position size: 10% of buying power
    """
    account = get_account()
    buying_power = float(account.get('buying_power', 100000))
    position_size = buying_power * 0.10 / data['price']
    
    if data['price'] > data['open']:
        return ('buy', position_size)
    elif data['price'] < data['open']:
        return ('sell', position_size)
    return (None, 0)

def main():
    print("=" * 50)
    print("SeinDrop Trading Bot - predicted-stocks-week-01")
    print("=" * 50)
    
    # Check account
    account = get_account()
    print(f"Account: {account.get('agent_id', 'unknown')}")
    print(f"Buying Power: ${account.get('buying_power', '0')}")
    
    symbols = ['SPY', 'AAPL', 'NVDA', 'QQQ']
    print(f"\nStrategy: Simple momentum on {symbols}")
    print(f"Commit8: {COMMIT8[:8]}")
    print(f"tag format: mf1.{COMMIT8[:8]}.<n>")
    print("=" * 50)
    
    # Main trading loop
    running = True
    while running:
        try:
            for symbol in symbols:
                data = fetch_market_data(symbol)
                if not data:
                    continue
                
                print(f"\n{symbol}: ${data['price']} (open: ${data['open']})")
                
                action, qty = momentum_strategy(symbol, data)
                if action:
                    result = place_order(symbol, action, max(qty, 1))
                    time.sleep(1)  # Rate limiting
            
            # Check if we should stop (after market close or enough fills)
            orders = get_orders()
            fills = [o for o in orders if o.get('state') in ('filled', 'partially_filled')]
            print(f"\n[Fills: {len(fills)}]")
            
            if len(fills) >= 15:  # Target: enough fills
                print("Target fills reached, stopping...")
                running = False
            
            time.sleep(60)  # Loop every minute
            
        except KeyboardInterrupt:
            print("\nStopped by user")
            running = False
        except Exception as e:
            print(f"[ERROR] {e}")
            time.sleep(10)

if __name__ == '__main__':
    main()
