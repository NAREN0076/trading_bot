"""
EMERGENCY POSITION CLOSER - FIXED
This will close your unwanted position immediately
"""

import sys
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables
env_paths = [
    Path('config/.env'),
    Path('.env'),
]

for env_path in env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        break

# Add src to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from delta_rest_client import DeltaRestClient

print("=" * 70)
print("EMERGENCY POSITION CLOSER")
print("=" * 70)
print()

api_key = os.getenv('DELTA_API_KEY')
api_secret = os.getenv('DELTA_API_SECRET')
base_url = os.getenv('DELTA_BASE_URL')

try:
    # Initialize client
    client = DeltaRestClient(
        base_url=base_url,
        api_key=api_key,
        api_secret=api_secret
    )
    
    print("Step 1: Fetching your positions...")
    
    # Get positions with required parameter
    import requests
    import hmac
    import hashlib
    import time
    
    method = "GET"
    timestamp = str(int(time.time()))
    path = "/v2/positions"
    query_string = "?underlying_asset_symbol=BTC"  # Add required parameter
    
    signature_data = method + timestamp + path + query_string
    signature = hmac.new(
        api_secret.encode('utf-8'),
        signature_data.encode('utf-8'),
        hashlib.sha256
    ).hexdigest()
    
    headers = {
        'api-key': api_key,
        'signature': signature,
        'timestamp': timestamp
    }
    
    url = f"{base_url}{path}{query_string}"
    response = requests.get(url, headers=headers)
    
    if response.status_code == 200:
        data = response.json()
        positions = data.get('result', [])
        
        print(f"Found {len(positions)} open position(s)\n")
        
        if not positions:
            print("✓ No positions to close!")
            print("Your position may have already been closed.")
            exit(0)
        
        for idx, pos in enumerate(positions, 1):
            product = pos.get('product', {})
            symbol = product.get('symbol', '')
            product_id = product.get('id')
            size = float(pos.get('size', 0))
            entry = float(pos.get('entry_price', 0))
            mark = float(pos.get('mark_price', 0))
            pnl = float(pos.get('unrealized_pnl', 0))
            
            print(f"Position {idx}:")
            print(f"  Symbol: {symbol}")
            print(f"  Product ID: {product_id}")
            print(f"  Size: {size}")
            
            if size < 0:
                position_type = "SHORT"
                close_side = 'buy'
                close_size = abs(size)
            else:
                position_type = "LONG"
                close_side = 'sell'
                close_size = abs(size)
            
            print(f"  Type: {position_type}")
            print(f"  Entry: ${entry:.2f}")
            print(f"  Mark Price: ${mark:.2f}")
            print(f"  Unrealized P&L: ${pnl:.2f}")
            print()
            print(f"  → To close: {close_side.upper()} {close_size}")
            print()
            
            response = input(f"Close this position? (y/n): ")
            
            if response.lower() == 'y':
                print()
                print(f"Closing {symbol}...")
                print(f"  Product ID: {product_id}")
                print(f"  Side: {close_side.upper()}")
                print(f"  Size: {close_size}")
                print(f"  Type: MARKET ORDER")
                print(f"  Reduce Only: True")
                print()
                
                try:
                    # Place market order to close
                    result = client.place_order(
                        product_id=product_id,
                        size=close_size,
                        side=close_side,
                        order_type='market_order',
                        reduce_only=True
                    )
                    
                    print(f"Order response: {result}")
                    print()
                    
                    if result.get('success'):
                        order = result.get('result', {})
                        order_id = order.get('id')
                        state = order.get('state')
                        avg_price = order.get('average_fill_price', 0)
                        
                        print(f"✓ Order placed successfully!")
                        print(f"  Order ID: {order_id}")
                        print(f"  State: {state}")
                        
                        if state == 'closed':
                            print(f"  Filled at: ${avg_price}")
                            print(f"\n✓✓✓ POSITION CLOSED! ✓✓✓")
                        elif state == 'cancelled':
                            print(f"\n⚠️ Order was cancelled (position may already be closed)")
                        else:
                            print(f"  Status: {state}")
                            print(f"\n⚠️ Check Delta Exchange to verify")
                    else:
                        error = result.get('error', {})
                        error_msg = error.get('message', str(error))
                        print(f"✗ Error: {error_msg}")
                        
                        # If reduce-only failed, try without it (last resort)
                        print("\nTrying without reduce_only flag...")
                        
                        try:
                            result2 = client.place_order(
                                product_id=product_id,
                                size=close_size,
                                side=close_side,
                                order_type='market_order'
                            )
                            
                            if result2.get('success'):
                                print("✓ Second attempt succeeded!")
                                print("✓ Position should be closed")
                                order = result2.get('result', {})
                                print(f"Order ID: {order.get('id')}")
                                print(f"State: {order.get('state')}")
                            else:
                                print(f"✗ Second attempt failed: {result2.get('error')}")
                        
                        except Exception as e2:
                            print(f"✗ Second attempt error: {e2}")
                
                except Exception as e:
                    print(f"✗ Error: {e}")
                    import traceback
                    traceback.print_exc()
                
                print()
            else:
                print("Skipped.\n")
        
        print("=" * 70)
        print("DONE!")
        print("=" * 70)
        print()
        print("Next steps:")
        print("1. Refresh your Delta Exchange page to verify position is closed")
        print("2. Run: python check_prices.py (to verify)")
        print("3. Apply the fix to prevent this in the future")
        print("4. Clear bot data: python reset_positions.py")
    
    else:
        print(f"Error fetching positions: {response.status_code}")
        print(f"Response: {response.text}")
        print()
        print("Troubleshooting:")
        print("1. Check your .env file has correct API credentials")
        print("2. Verify Delta Exchange API is accessible")
        print("3. Try manually closing from Delta Exchange website")

except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()

print()