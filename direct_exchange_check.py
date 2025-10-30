"""
Direct Exchange Order & Position Checker
Shows EVERYTHING from Delta Exchange
"""

import requests
import hmac
import hashlib
import time
import os
from dotenv import load_dotenv
from datetime import datetime

load_dotenv('config/.env')

API_KEY = os.getenv('DELTA_API_KEY')
API_SECRET = os.getenv('DELTA_API_SECRET')
BASE_URL = os.getenv('DELTA_BASE_URL')

def make_authenticated_request(method, endpoint, params=None):
    """Make authenticated API request"""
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
        'timestamp': timestamp,
        'Content-Type': 'application/json'
    }
    
    url = f"{BASE_URL}{endpoint}"
    
    if method == 'GET':
        response = requests.get(url, headers=headers, params=params or {})
    else:
        response = requests.post(url, headers=headers, json=params or {})
    
    return response.json() if response.status_code == 200 else None

print("=" * 90)
print("DIRECT DELTA EXCHANGE STATUS CHECK")
print("=" * 90)
print(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print(f"API URL: {BASE_URL}")

# 1. Check ALL orders (all states)
print("\n" + "=" * 90)
print("ALL ORDERS (ALL STATES)")
print("=" * 90)

for state in ['open', 'pending', 'closed', 'cancelled']:
    result = make_authenticated_request('GET', '/v2/orders', {'state': state})
    if result and result.get('result'):
        orders = result['result']
        btc_orders = [o for o in orders if 'BTC' in o.get('product_symbol', '')]
        
        if btc_orders:
            print(f"\n{state.upper()} ORDERS ({len(btc_orders)}):")
            for order in btc_orders[:5]:  # Show first 5
                symbol = order.get('product_symbol')
                side = order.get('side')
                size = order.get('size')
                order_type = order.get('order_type')
                stop_type = order.get('stop_order_type')
                stop_price = order.get('stop_price')
                limit_price = order.get('limit_price')
                order_id = order.get('id')
                created = order.get('created_at', '')[:19]
                
                print(f"\n  📋 {symbol}")
                print(f"     ID: {order_id}")
                print(f"     Side: {side.upper()} | Size: {size}")
                print(f"     Type: {order_type}")
                if stop_type:
                    print(f"     Stop Type: {stop_type}")
                if stop_price:
                    print(f"     Stop Price: ${stop_price}")
                if limit_price:
                    print(f"     Limit Price: ${limit_price}")
                print(f"     Created: {created}")

# 2. Check positions
print("\n" + "=" * 90)
print("CURRENT POSITIONS")
print("=" * 90)

positions = make_authenticated_request('GET', '/v2/positions')
if positions and positions.get('result'):
    btc_positions = [p for p in positions['result'] if 'BTC' in p.get('product_symbol', '')]
    
    if btc_positions:
        print(f"\n✓ Found {len(btc_positions)} BTC positions:")
        for pos in btc_positions:
            symbol = pos.get('product_symbol')
            size = pos.get('size')
            entry = pos.get('entry_price')
            mark = pos.get('mark_price')
            unrealized = pos.get('unrealized_pnl', 0)
            realized = pos.get('realized_pnl', 0)
            
            print(f"\n  📊 {symbol}")
            print(f"     Size: {size}")
            print(f"     Entry: ${entry}")
            print(f"     Mark: ${mark}")
            print(f"     Unrealized P&L: ${unrealized:+.2f}")
            print(f"     Realized P&L: ${realized:+.2f}")
    else:
        print("\n❌ No BTC positions found")
else:
    print("\n❌ No positions found")

# 3. Get wallet balance
print("\n" + "=" * 90)
print("WALLET BALANCE")
print("=" * 90)

balances = make_authenticated_request('GET', '/v2/wallet/balances')
if balances and balances.get('result'):
    print("\n💰 Account Balances:")
    for bal in balances['result'][:5]:
        symbol = bal.get('asset_symbol')
        available = bal.get('available_balance')
        total = bal.get('balance')
        print(f"  {symbol}: Available: {available} | Total: {total}")

# 4. Check for SPECIFIC stop loss orders
print("\n" + "=" * 90)
print("STOP LOSS ORDERS (DETAILED)")
print("=" * 90)

all_open = make_authenticated_request('GET', '/v2/orders', {'state': 'open'})
if all_open and all_open.get('result'):
    all_orders = all_open['result']
    
    # Filter for stop loss orders
    sl_orders = [o for o in all_orders if o.get('stop_order_type') or o.get('stop_price')]
    
    if sl_orders:
        print(f"\n🛡️  Found {len(sl_orders)} orders with stop loss:")
        for order in sl_orders:
            print(f"\n  Order ID: {order.get('id')}")
            print(f"  Symbol: {order.get('product_symbol')}")
            print(f"  Side: {order.get('side')}")
            print(f"  Size: {order.get('size')}")
            print(f"  Order Type: {order.get('order_type')}")
            print(f"  Stop Order Type: {order.get('stop_order_type')}")
            print(f"  Stop Price: ${order.get('stop_price')}")
            print(f"  Limit Price: ${order.get('limit_price')}")
            print(f"  State: {order.get('state')}")
            print(f"  Created: {order.get('created_at')}")
    else:
        print("\n❌ No stop loss orders found in open orders")
        
        # Check if they're in pending state
        pending = make_authenticated_request('GET', '/v2/orders', {'state': 'pending'})
        if pending and pending.get('result'):
            pending_sl = [o for o in pending['result'] if o.get('stop_order_type')]
            if pending_sl:
                print(f"\n⏳ Found {len(pending_sl)} PENDING stop loss orders:")
                for order in pending_sl:
                    print(f"  {order.get('product_symbol')} - Stop: ${order.get('stop_price')}")

# 5. Summary
print("\n" + "=" * 90)
print("SUMMARY")
print("=" * 90)

open_result = make_authenticated_request('GET', '/v2/orders', {'state': 'open'})
pending_result = make_authenticated_request('GET', '/v2/orders', {'state': 'pending'})

total_open = len(open_result.get('result', [])) if open_result else 0
total_pending = len(pending_result.get('result', [])) if pending_result else 0
total_positions = len(btc_positions) if positions and positions.get('result') else 0

print(f"\n📊 Total Open Orders: {total_open}")
print(f"⏳ Total Pending Orders: {total_pending}")
print(f"📈 Total BTC Positions: {total_positions}")

if total_positions == 0 and (total_open > 0 or total_pending > 0):
    print("\n⚠️  You have orders but no positions!")
    print("   This means:")
    print("   - Stop loss orders are still active")
    print("   - But the positions they protect are closed")
    print("   - You should cancel these orphaned SL orders")

print("\n" + "=" * 90)