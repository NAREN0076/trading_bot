"""
Quick Fix Script - Clear Put Position and Move Call to Breakeven
"""

import sys
import os
import json

print("=" * 70)
print("QUICK FIX - PUT POSITION SYNC")
print("=" * 70)
print()

# Check if position file exists
position_file = 'data/current_positions.json'

if not os.path.exists(position_file):
    print("✗ No position file found at:", position_file)
    print("Nothing to fix!")
    exit(0)

# Load current data
print("Loading current position data...")
with open(position_file, 'r') as f:
    data = json.load(f)

print()
print("Current Data:")
print("-" * 70)
print(json.dumps(data, indent=2))
print()

# Show what we found
if data.get('put_position'):
    print("⚠️  PUT POSITION FOUND IN LOCAL DATA")
    print(f"   Symbol: {data['put_position'].get('symbol')}")
    print(f"   Entry: ${data['put_entry_price']}")
    print(f"   SL: ${data['put_sl_price']}")
    print()
    print("   But you confirmed it's closed on Delta Exchange!")
else:
    print("✓ Put position already cleared")

print()

if data.get('call_position'):
    print("✓ CALL POSITION FOUND")
    print(f"   Symbol: {data['call_position'].get('symbol')}")
    print(f"   Entry: ${data['call_entry_price']}")
    print(f"   Current SL: ${data['call_sl_price']}")
    print()
    if data['call_sl_price'] != data['call_entry_price']:
        print("   ⚠️  Call SL should be at BREAKEVEN (entry price)")
        print(f"   Should be: ${data['call_entry_price']}")
else:
    print("No call position found")

print()
print("=" * 70)
print("FIX OPTIONS:")
print("=" * 70)
print()
print("1. Clear PUT position (it's closed on exchange)")
print("2. Move CALL SL to breakeven")
print("3. Mark one_leg_hit_sl = True")
print()

response = input("Apply these fixes? (y/n): ")

if response.lower() != 'y':
    print("Fix cancelled.")
    exit(0)

print()
print("Applying fixes...")

# Apply fixes
changes_made = []

# Fix 1: Clear put position
if data.get('put_position'):
    data['put_position'] = None
    data['put_entry_price'] = None
    data['put_sl_price'] = None
    changes_made.append("✓ Cleared PUT position data")

# Fix 2: Move call SL to breakeven
if data.get('call_position') and data.get('call_entry_price'):
    old_sl = data['call_sl_price']
    data['call_sl_price'] = data['call_entry_price']
    changes_made.append(f"✓ Moved CALL SL: ${old_sl} → ${data['call_sl_price']} (breakeven)")

# Fix 3: Mark one leg hit SL
if not data.get('one_leg_hit_sl'):
    data['one_leg_hit_sl'] = True
    changes_made.append("✓ Set one_leg_hit_sl = True")

# Update timestamp
from datetime import datetime
import pytz
ist = pytz.timezone('Asia/Kolkata')
data['timestamp'] = datetime.now(ist).isoformat()

# Save
with open(position_file, 'w') as f:
    json.dump(data, f, indent=2)

print()
for change in changes_made:
    print(change)

print()
print("=" * 70)
print("✓ FIXES APPLIED SUCCESSFULLY!")
print("=" * 70)
print()

print("Updated Data:")
print("-" * 70)
print(json.dumps(data, indent=2))
print()

print("=" * 70)
print("NEXT STEPS:")
print("=" * 70)
print()
print("1. Restart Flask server:")
print("   Ctrl+C in Flask terminal, then: python api_server.py")
print()
print("2. Refresh your dashboard:")
print("   Click the 🔄 Refresh button or reload browser")
print()
print("3. You should now see:")
print("   - Only CALL position (Put cleared)")
print("   - Call SL at breakeven")
print("   - Updated P&L")
print()
print("4. Optional - Start bot for monitoring:")
print("   Click ▶️ Start Bot in dashboard")
print()