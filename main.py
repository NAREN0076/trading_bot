"""
Main entry point for Short Straddle Trading Bot
"""

import sys
import os

# Add src directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from strategy import ShortStraddleStrategy


def main():
    """
    Run the short straddle strategy with monitoring
    """
    print("""
    ╔══════════════════════════════════════════════════════════╗
    ║                                                          ║
    ║         SHORT STRADDLE OPTIONS TRADING BOT              ║
    ║              Delta Exchange (Demo)                      ║
    ║                                                          ║
    ╚══════════════════════════════════════════════════════════╝
    
    Strategy Details:
    ─────────────────────────────────────────────────────────
    • Entry Time: 10:00 AM IST Daily
    • Structure: Sell ATM Call + ATM Put (0 DTE)
    • Stop Loss: 50% on each leg independently
    • Adjustment: One leg SL → Move other to breakeven
    • Exit: Hold till expiry
    • Monitoring: Real-time P&L tracking every 60 seconds
    ─────────────────────────────────────────────────────────
    
    Press Ctrl+C to stop the bot
    
    """)
    
    try:
        # Initialize and run strategy with monitoring
        strategy = ShortStraddleStrategy()
        strategy.run()
        
    except KeyboardInterrupt:
        print("\n\n✓ Bot stopped successfully")
        sys.exit(0)
        
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()