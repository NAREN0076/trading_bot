"""
Manual Position Sync Script - FIXED
Fetches current positions from Delta Exchange and updates local data
"""

import sys
import os
import requests

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from strategy import ShortStraddleStrategy

def sync_positions():
    """Sync positions from Delta Exchange"""
    print("=" * 70)
    print("SYNCING POSITIONS FROM DELTA EXCHANGE")
    print("=" * 70)
    print()
    
    try:
        # Initialize strategy
        strategy = ShortStraddleStrategy()
        
        # Get current positions from Delta Exchange using requests
        print("Fetching positions from Delta Exchange...")
        
        url = f"{strategy.base_url}/v2/positions"
        
        # Generate signature for authentication
        method = "GET"
        timestamp = str(int(time.time()))
        path = "/v2/positions"
        
        import hmac
        import hashlib
        import time
        
        signature_data = method + timestamp + path
        signature = hmac.new(
            strategy.api_secret.encode('utf-8'),
            signature_data.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        headers = {
            'api-key': strategy.api_key,
            'signature': signature,
            'timestamp': timestamp
        }
        
        response = requests.get(url, headers=headers)
        
        if response.status_code == 200:
            data = response.json()
            positions = data.get('result', [])
        else:
            print(f"Error fetching positions: {response.status_code}")
            print(f"Response: {response.text}")
            positions = []
        
        print(f"\nFound {len(positions)} open position(s) on Delta Exchange:")
        print()
        
        open_symbols = []
        for pos in positions:
            product = pos.get('product', {})
            symbol = product.get('symbol', 'Unknown')
            open_symbols.append(symbol)
            
            size = pos.get('size', 0)
            entry_price = pos.get('entry_price', 0)
            mark_price = pos.get('mark_price', 0)
            unrealized_pnl = pos.get('unrealized_pnl', 0)
            
            print(f"  Symbol: {symbol}")
            print(f"  Size: {size}")
            print(f"  Entry Price: ${entry_price}")
            print(f"  Mark Price: ${mark_price}")
            print(f"  Unrealized P&L: ${unrealized_pnl}")
            print()
        
        # Check what we have in local storage
        print("-" * 70)
        print("LOCAL STORAGE STATUS:")
        print("-" * 70)
        
        call_symbol = None
        put_symbol = None
        
        if strategy.call_position:
            call_symbol = strategy.call_position.get('symbol')
            print(f"\nCall Position (Local):")
            print(f"  Symbol: {call_symbol}")
            print(f"  Entry: ${strategy.call_entry_price}")
            print(f"  SL: ${strategy.call_sl_price}")
        else:
            print("\nCall Position: None (Closed)")
        
        if strategy.put_position:
            put_symbol = strategy.put_position.get('symbol')
            print(f"\nPut Position (Local):")
            print(f"  Symbol: {put_symbol}")
            print(f"  Entry: ${strategy.put_entry_price}")
            print(f"  SL: ${strategy.put_sl_price}")
        else:
            print("\nPut Position: None (Closed)")
        
        print()
        print(f"One leg hit SL: {strategy.one_leg_hit_sl}")
        
        # Sync logic
        print()
        print("=" * 70)
        print("DISCREPANCY CHECK:")
        print("=" * 70)
        print()
        
        needs_sync = False
        
        # Check if put is closed on exchange but open locally
        if strategy.put_position and put_symbol not in open_symbols:
            print("⚠️  PUT POSITION DISCREPANCY DETECTED!")
            print(f"   Local shows: {put_symbol} (OPEN)")
            print(f"   Exchange shows: NOT IN POSITIONS (CLOSED)")
            print()
            print("   This likely means:")
            print("   - Put stop loss was triggered")
            print("   - Bot was not running to detect it")
            print("   - Local data is stale")
            print()
            needs_sync = True
        
        # Check if call is closed on exchange but open locally
        if strategy.call_position and call_symbol not in open_symbols:
            print("⚠️  CALL POSITION DISCREPANCY DETECTED!")
            print(f"   Local shows: {call_symbol} (OPEN)")
            print(f"   Exchange shows: NOT IN POSITIONS (CLOSED)")
            print()
            needs_sync = True
        
        if not needs_sync:
            print("✓ No discrepancies found - local data matches exchange!")
            print()
            return
        
        # Offer to sync
        print("=" * 70)
        print("SYNC REQUIRED")
        print("=" * 70)
        print()
        
        response = input("Do you want to sync the data now? (y/n): ")
        
        if response.lower() != 'y':
            print("Sync cancelled.")
            return
        
        # Perform sync
        print()
        print("Syncing...")
        
        # If put is closed
        if strategy.put_position and put_symbol not in open_symbols:
            print(f"\n1. Clearing PUT position data ({put_symbol})")
            strategy.put_position = None
            strategy.put_entry_price = None
            strategy.put_sl_price = None
            
            # Mark that one leg hit SL
            if not strategy.one_leg_hit_sl:
                strategy.one_leg_hit_sl = True
                print("2. Marking one_leg_hit_sl = True")
            
            # Move call to breakeven if it exists
            if strategy.call_position and strategy.call_entry_price:
                old_sl = strategy.call_sl_price
                strategy.call_sl_price = strategy.call_entry_price
                print(f"3. Moving CALL SL to BREAKEVEN:")
                print(f"   Old SL: ${old_sl}")
                print(f"   New SL: ${strategy.call_sl_price} (Entry Price)")
        
        # If call is closed
        if strategy.call_position and call_symbol not in open_symbols:
            print(f"\n1. Clearing CALL position data ({call_symbol})")
            strategy.call_position = None
            strategy.call_entry_price = None
            strategy.call_sl_price = None
        
        # Save updated data
        strategy.save_positions()
        print()
        print("✓ Position data synced and saved to file!")
        
        print()
        print("=" * 70)
        print("SYNC COMPLETE")
        print("=" * 70)
        print()
        print("Current status after sync:")
        if strategy.call_position:
            print(f"  Call: OPEN (SL at ${strategy.call_sl_price})")
        else:
            print(f"  Call: CLOSED")
        
        if strategy.put_position:
            print(f"  Put: OPEN (SL at ${strategy.put_sl_price})")
        else:
            print(f"  Put: CLOSED")
        
        print()
        print("Next steps:")
        print("1. Restart Flask server: python api_server.py")
        print("2. Refresh dashboard to see updated data")
        print("3. Start bot for continued monitoring")
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    sync_positions()