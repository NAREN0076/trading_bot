"""
Live Position Monitoring Script
Monitors open positions in real-time
"""

import sys
import os
import time
from datetime import datetime

sys.path.append('src')
from strategy import ShortStraddleStrategy

def clear_screen():
    """Clear terminal screen"""
    os.system('cls' if os.name == 'nt' else 'clear')

def monitor_positions():
    """Monitor positions with live updates"""
    print("=" * 70)
    print("LIVE POSITION MONITOR")
    print("=" * 70)
    print("Initializing...")
    
    strategy = ShortStraddleStrategy()
    
    # Check if we have open positions
    if not strategy.call_position and not strategy.put_position:
        print("\n❌ No open positions found!")
        print("\nTo open a position, run: python src/strategy.py")
        return
    
    print("✓ Positions detected!")
    print("\nMonitoring will update every 30 seconds...")
    print("Press Ctrl+C to stop\n")
    
    time.sleep(2)
    
    try:
        iteration = 0
        while True:
            iteration += 1
            
            # Clear screen for clean display
            if iteration > 1:
                clear_screen()
            
            current_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            print("╔" + "=" * 68 + "╗")
            print(f"║  LIVE POSITION MONITOR - {current_time}  ║")
            print("╚" + "=" * 68 + "╝")
            
            if strategy.call_position or strategy.put_position:
                # Get current prices
                if strategy.call_position:
                    call_current = strategy.get_option_price(strategy.call_position['id'])
                else:
                    call_current = None
                
                if strategy.put_position:
                    put_current = strategy.get_option_price(strategy.put_position['id'])
                else:
                    put_current = None
                
                # Calculate P&L
                total_pnl = 0
                total_entry = 0
                
                print("\n┌─────────────────────────────────────────────────────────────────┐")
                print("│ CALL POSITION                                                   │")
                print("└─────────────────────────────────────────────────────────────────┘")
                
                if strategy.call_position and call_current:
                    call_pnl = strategy.call_entry_price - call_current
                    call_pnl_pct = (call_pnl / strategy.call_entry_price) * 100
                    total_pnl += call_pnl
                    total_entry += strategy.call_entry_price
                    
                    status_icon = "🟢" if call_pnl > 0 else "🔴" if call_pnl < 0 else "⚪"
                    
                    print(f"  Symbol:        {strategy.call_position['symbol']}")
                    print(f"  Entry Price:   ${strategy.call_entry_price:.2f}")
                    print(f"  Current Price: ${call_current:.2f}")
                    print(f"  Stop Loss:     ${strategy.call_sl_price:.2f}")
                    print(f"  P&L:           {status_icon} ${call_pnl:+.2f} ({call_pnl_pct:+.1f}%)")
                    
                    # Warning if close to SL
                    distance_to_sl = ((strategy.call_sl_price - call_current) / call_current) * 100
                    if distance_to_sl < 10:
                        print(f"  ⚠️  WARNING: {distance_to_sl:.1f}% from Stop Loss!")
                else:
                    print("  ✗ CLOSED")
                
                print("\n┌─────────────────────────────────────────────────────────────────┐")
                print("│ PUT POSITION                                                    │")
                print("└─────────────────────────────────────────────────────────────────┘")
                
                if strategy.put_position and put_current:
                    put_pnl = strategy.put_entry_price - put_current
                    put_pnl_pct = (put_pnl / strategy.put_entry_price) * 100
                    total_pnl += put_pnl
                    total_entry += strategy.put_entry_price
                    
                    status_icon = "🟢" if put_pnl > 0 else "🔴" if put_pnl < 0 else "⚪"
                    
                    print(f"  Symbol:        {strategy.put_position['symbol']}")
                    print(f"  Entry Price:   ${strategy.put_entry_price:.2f}")
                    print(f"  Current Price: ${put_current:.2f}")
                    print(f"  Stop Loss:     ${strategy.put_sl_price:.2f}")
                    print(f"  P&L:           {status_icon} ${put_pnl:+.2f} ({put_pnl_pct:+.1f}%)")
                    
                    # Warning if close to SL
                    distance_to_sl = ((strategy.put_sl_price - put_current) / put_current) * 100
                    if distance_to_sl < 10:
                        print(f"  ⚠️  WARNING: {distance_to_sl:.1f}% from Stop Loss!")
                else:
                    print("  ✗ CLOSED")
                
                # Total P&L
                if total_entry > 0:
                    total_pnl_pct = (total_pnl / total_entry) * 100
                    
                    print("\n┌─────────────────────────────────────────────────────────────────┐")
                    print("│ TOTAL STRADDLE P&L                                              │")
                    print("└─────────────────────────────────────────────────────────────────┘")
                    
                    status_icon = "🟢" if total_pnl > 0 else "🔴" if total_pnl < 0 else "⚪"
                    print(f"  {status_icon} Total P&L: ${total_pnl:+.2f} ({total_pnl_pct:+.1f}%)")
                    print(f"  Max Profit: ${total_entry:.2f}")
                    
                    if strategy.one_leg_hit_sl:
                        print("\n  ⚠️  One leg stopped out - Remaining leg at BREAKEVEN SL")
                
                print("\n" + "─" * 69)
                print(f"  Last Update: {current_time}")
                print(f"  Next Update: 30 seconds")
                print("─" * 69)
                
            else:
                print("\n✓ All positions closed!")
                print("\nExiting monitor...")
                break
            
            # Wait 30 seconds before next update
            time.sleep(30)
            
    except KeyboardInterrupt:
        print("\n\n" + "=" * 70)
        print("Monitor stopped by user")
        print("=" * 70)

if __name__ == "__main__":
    monitor_positions()