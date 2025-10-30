"""
Complete Reset Script - Clear All Stale Data
This will reset your local position data and fetch fresh info from Delta Exchange
"""

import sys
import os
import json
from datetime import datetime
import pytz

print("=" * 70)
print("COMPLETE POSITION DATA RESET")
print("=" * 70)
print()

# Step 1: Check current local data
position_file = 'data/current_positions.json'

if os.path.exists(position_file):
    print("Step 1: Found existing position file")
    with open(position_file, 'r') as f:
        old_data = json.load(f)
    
    print("\nOld Data:")
    print(f"  Call: {old_data.get('call_position', {}).get('symbol') if old_data.get('call_position') else 'None'}")
    print(f"  Put: {old_data.get('put_position', {}).get('symbol') if old_data.get('put_position') else 'None'}")
    print(f"  Timestamp: {old_data.get('timestamp')}")
else:
    print("Step 1: No existing position file found")
    old_data = None

print()
print("-" * 70)
print()

# Step 2: Ask user about current actual positions
print("Step 2: Let's identify your ACTUAL current positions")
print()
print("Based on your Delta Exchange screenshot, you have:")
print("  - 1 CALL position open (C-BTC-111200-241025)")
print()

response = input("Is this correct? Do you have ONLY a CALL position open? (y/n): ")
print()

if response.lower() != 'y':
    print("Please verify your positions on Delta Exchange first.")
    print("Then run this script again.")
    exit(0)

# Step 3: Get call details
print("Step 3: Enter your CALL position details from Delta Exchange")
print()

call_symbol = input("Call Symbol (e.g., C-BTC-111200-241025): ").strip()
call_entry = input("Call Entry Price (e.g., 410): ").strip()
call_current = input("Call Current Price (e.g., 147): ").strip()

try:
    call_entry = float(call_entry)
    call_current = float(call_current)
except:
    print("Invalid price format. Please enter numbers only.")
    exit(1)

print()
print("Step 4: Set Call Stop Loss")
print()
print("Since one leg already hit SL, your Call should be at BREAKEVEN.")
call_sl = call_entry  # Set to breakeven

print(f"Call SL will be set to: ${call_sl} (breakeven)")
print()

response = input("Is this correct? (y/n): ")
if response.lower() != 'y':
    call_sl_input = input("Enter desired Call SL: ").strip()
    try:
        call_sl = float(call_sl_input)
    except:
        print("Invalid SL. Using breakeven.")
        call_sl = call_entry

# Step 5: Create fresh position data
print()
print("=" * 70)
print("Creating fresh position data...")
print("=" * 70)
print()

ist = pytz.timezone('Asia/Kolkata')

# Parse call symbol to extract strike and expiry
parts = call_symbol.split('-')
if len(parts) >= 3:
    strike = parts[2]
    product_symbol = call_symbol
else:
    strike = "111200"
    product_symbol = call_symbol

new_data = {
    'call_position': {
        'symbol': call_symbol,
        'strike_price': strike,
        'id': None,  # We don't have this, but it's okay
    },
    'put_position': None,  # Put is closed
    'call_entry_price': call_entry,
    'put_entry_price': None,
    'call_sl_price': call_sl,
    'put_sl_price': None,
    'one_leg_hit_sl': True,  # Put hit SL
    'timestamp': datetime.now(ist).isoformat()
}

# Step 6: Save new data
data_dir = 'data'
if not os.path.exists(data_dir):
    os.makedirs(data_dir)

with open(position_file, 'w') as f:
    json.dump(new_data, f, indent=2)

print("✓ New position data saved!")
print()

print("New Data:")
print("-" * 70)
print(json.dumps(new_data, indent=2))
print()

# Step 7: Summary
print("=" * 70)
print("RESET COMPLETE!")
print("=" * 70)
print()

print("Summary:")
print(f"  ✓ Call Position: {call_symbol}")
print(f"  ✓ Call Entry: ${call_entry}")
print(f"  ✓ Call Current: ${call_current}")
print(f"  ✓ Call SL: ${call_sl} (breakeven)")
print(f"  ✓ Call P&L: ${call_entry - call_current:.2f} (+{((call_entry - call_current) / call_entry * 100):.1f}%)")
print()
print(f"  ✓ Put Position: CLOSED (SL hit)")
print(f"  ✓ One leg hit SL: True")
print()

print("=" * 70)
print("NEXT STEPS:")
print("=" * 70)
print()
print("1. Restart Flask server:")
print("   Press Ctrl+C in Flask terminal")
print("   Then run: python api_server.py")
print()
print("2. Refresh your dashboard:")
print("   Click the 🔄 Refresh button")
print()
print("3. Your dashboard should now show:")
print("   - Only CALL position (Put cleared)")
print("   - Correct prices")
print("   - Call at breakeven SL")
print()
print("4. Optional: Start bot for monitoring")
print("   Click ▶️ Start Bot")
print()