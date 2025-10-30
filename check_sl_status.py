"""
Stop Loss & Breakeven Status Checker
Monitors SL orders on exchange and checks if they've triggered
"""

import sys
import os
sys.path.append('src')

from strategy import ShortStraddleStrategy
import requests
import hmac
import hashlib
import time
import json
from dotenv import load_dotenv

load_dotenv('config/.env')

API_KEY = os.getenv('DELTA_API_KEY')
API_SECRET = os.getenv('DELTA_API_SECRET')
BASE_URL = os.getenv('DELTA_BASE_URL')

def get_all_orders():
    """Get all orders (open and filled)"""
    endpoint = "/v2/orders"
    method = "GET"
    timestamp = str(int(time.time()))
    
    signature_string = method + timestamp + endpoint
    signature = hmac.new(
        API_SECRET.encode('utf-8'),
        signature_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    headers = {
        'api-key': API_KEY,
        'signature': signature,
        'timestamp': timestamp
    }
    
    # Get open orders
    open_orders = requests.get(f"{BASE_URL}{endpoint}", headers=headers, params={'state': 'open'}).json()
    
    # Get filled orders
    timestamp = str(int(time.time()))
    signature_string = method + timestamp + endpoint
    signature = hmac.new(
        API_SECRET.encode('utf-8'),
        signature_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    headers['signature'] = signature
    headers['timestamp'] = timestamp
    
    filled_orders = requests.get(f"{BASE_URL}{endpoint}", headers=headers, params={'state': 'closed'}).json()
    
    return open_orders.get('result', []), filled_orders.get('result', [])

def check_positions():
    """Check current positions"""
    endpoint = "/v2/positions"
    method = "GET"
    timestamp = str(int(time.time()))
    
    signature_string = method + timestamp + endpoint
    signature = hmac.new(
        API_SECRET.encode('utf-8'),
        signature_string.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    headers = {
        'api-key': API_KEY,
        'signature': signature,
        'timestamp': timestamp
    }
    
    response = requests.get(f"{BASE_URL}{endpoint}", headers=headers)
    if response.status_code == 200:
        return response.json().get('result', [])
    return []

print("=" * 80)
print("STOP LOSS & BREAKEVEN STATUS MONITOR")
print("=" * 80)

# Load strategy
strategy = ShortStraddleStrategy()

if not strategy.call_position and not strategy.put_position:
    print("\n❌ No positions loaded from saved data!")
    print("\nChecking exchange directly...")

# Get all orders
print("\n📋 Fetching orders from Delta Exchange...")
open_orders, filled_orders = get_all_orders()

# Get positions
print("📋 Fetching positions from Delta Exchange...")
positions = check_positions()

print("\n" + "=" * 80)
print("EXCHANGE STATUS")
print("=" * 80)

# Check positions
print("\n📊 CURRENT POSITIONS:")
if positions:
    for pos in positions:
        if 'BTC' in pos.get('product_symbol', ''):
            symbol = pos.get('product_symbol')
            size = pos.get('size')
            entry = pos.get('entry_price')
            mark = pos.get('mark_price')
            pnl = pos.get('realized_pnl', 0) + pos.get('unrealized_pnl', 0)
            
            print(f"\n  Symbol: {symbol}")
            print(f"  Size: {size}")
            print(f"  Entry: ${entry}")
            print(f"  Current: ${mark}")
            print(f"  P&L: ${pnl:+.2f}")
else:
    print("  ❌ No open positions found on exchange")
    print("  (This means SL might have triggered and closed positions)")

# Check stop loss orders
print("\n" + "=" * 80)
print("STOP LOSS ORDERS STATUS")
print("=" * 80)

sl_orders = [o for o in open_orders if o.get('stop_order_type') == 'stop_loss_order']

if sl_orders:
    print(f"\n✅ Found {len(sl_orders)} ACTIVE stop loss orders:")
    for order in sl_orders:
        symbol = order.get('product_symbol')
        trigger = order.get('stop_price')
        limit = order.get('limit_price')
        side = order.get('side')
        size = order.get('size')
        order_id = order.get('id')
        state = order.get('state')
        
        print(f"\n  🛡️ {symbol}")
        print(f"     Order ID: {order_id}")
        print(f"     Side: {side.upper()}")
        print(f"     Size: {size}")
        print(f"     Trigger Price: ${trigger}")
        print(f"     Limit Price: ${limit}")
        print(f"     Status: {state.upper()}")
        
        # Check if close to trigger
        if strategy.call_position and symbol == strategy.call_position['symbol']:
            current = strategy.get_option_price(strategy.call_position['id'])
            if current:
                distance = ((float(trigger) - current) / current) * 100
                print(f"     Current Price: ${current:.2f}")
                print(f"     Distance to Trigger: {distance:.1f}%")
                if distance < 20:
                    print(f"     ⚠️  CLOSE TO STOP LOSS!")
        
        if strategy.put_position and symbol == strategy.put_position['symbol']:
            current = strategy.get_option_price(strategy.put_position['id'])
            if current:
                distance = ((float(trigger) - current) / current) * 100
                print(f"     Current Price: ${current:.2f}")
                print(f"     Distance to Trigger: {distance:.1f}%")
                if distance < 20:
                    print(f"     ⚠️  CLOSE TO STOP LOSS!")
else:
    print("\n❌ No active stop loss orders found!")
    print("   This could mean:")
    print("   1. Stop loss orders haven't been placed yet")
    print("   2. Stop loss orders were triggered and filled")
    print("   3. Stop loss orders were manually cancelled")

# Check for triggered (filled) SL orders
print("\n" + "=" * 80)
print("TRIGGERED STOP LOSS HISTORY (Last 10 orders)")
print("=" * 80)

triggered_sl = [o for o in filled_orders[:10] if o.get('stop_order_type') == 'stop_loss_order']

if triggered_sl:
    print(f"\n🔴 Found {len(triggered_sl)} TRIGGERED stop loss orders:")
    for order in triggered_sl:
        symbol = order.get('product_symbol')
        fill_price = order.get('average_fill_price')
        side = order.get('side')
        size = order.get('size')
        time_filled = order.get('updated_at')
        
        print(f"\n  ❌ STOP LOSS TRIGGERED: {symbol}")
        print(f"     Side: {side.upper()}")
        print(f"     Size: {size}")
        print(f"     Fill Price: ${fill_price}")
        print(f"     Time: {time_filled}")
        print(f"     ⚠️  THIS POSITION WAS CLOSED BY STOP LOSS")
else:
    print("\n✅ No stop loss orders have been triggered")
    print("   All positions are still active")

# Check breakeven status
print("\n" + "=" * 80)
print("BREAKEVEN ADJUSTMENT STATUS")
print("=" * 80)

if strategy.one_leg_hit_sl:
    print("\n⚠️  ONE LEG HAS HIT STOP LOSS!")
    print("   Remaining leg should be at BREAKEVEN stop loss")
    
    if strategy.call_position and not strategy.put_position:
        print(f"\n   Call position still active:")
        print(f"   Entry: ${strategy.call_entry_price:.2f}")
        print(f"   Breakeven SL: ${strategy.call_sl_price:.2f}")
        print(f"   (SL should equal entry price)")
        
        if abs(strategy.call_sl_price - strategy.call_entry_price) < 0.01:
            print("   ✅ Confirmed: SL is at breakeven")
        else:
            print("   ⚠️  SL is NOT at breakeven - needs adjustment")
    
    if strategy.put_position and not strategy.call_position:
        print(f"\n   Put position still active:")
        print(f"   Entry: ${strategy.put_entry_price:.2f}")
        print(f"   Breakeven SL: ${strategy.put_sl_price:.2f}")
        print(f"   (SL should equal entry price)")
        
        if abs(strategy.put_sl_price - strategy.put_entry_price) < 0.01:
            print("   ✅ Confirmed: SL is at breakeven")
        else:
            print("   ⚠️  SL is NOT at breakeven - needs adjustment")
else:
    print("\n✅ Both legs still active")
    print("   No breakeven adjustment needed yet")

# Final summary
print("\n" + "=" * 80)
print("SUMMARY")
print("=" * 80)

active_positions = len([p for p in positions if 'BTC' in p.get('product_symbol', '')])
active_sl_orders = len(sl_orders)
triggered_sl_count = len(triggered_sl)

print(f"\n📊 Active Positions: {active_positions}")
print(f"🛡️  Active SL Orders: {active_sl_orders}")
print(f"🔴 Triggered SLs: {triggered_sl_count}")

if active_positions == 2 and active_sl_orders == 2:
    print("\n✅ STATUS: All good! Both positions protected by stop loss")
elif active_positions == 1 and active_sl_orders == 1:
    print("\n⚠️  STATUS: One leg closed (likely stop loss hit), one remaining")
    print("   Check if remaining leg is at breakeven SL")
elif active_positions == 0:
    print("\n❌ STATUS: No positions open (both closed or SL triggered)")
else:
    print("\n⚠️  STATUS: Unexpected state - manual check recommended")

print("\n" + "=" * 80)