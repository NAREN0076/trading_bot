"""
Short Straddle Options Strategy for Delta Exchange
FIXED VERSION with all improvements
"""

from datetime import datetime, timedelta
import time
import hmac
import hashlib
import json
import requests
from delta_rest_client import DeltaRestClient
import pytz
import os
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables
env_paths = [
    Path(__file__).parent.parent / 'config' / '.env',
    Path('config/.env'),
    Path('.env'),
]

for env_path in env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        break


class ShortStraddleStrategy:
    """
    Short Straddle Strategy:
    - Entry: 10:00 AM IST daily
    - Sell ATM Call + ATM Put (0 DTE)
    - Stop Loss: 50% on each leg
    - Adjustment: If one leg hits SL, move other to breakeven
    - Exit: Hold till expiry
    """
    
    def __init__(self):
        """Initialize strategy with Delta Exchange client"""
        self.api_key = os.getenv('DELTA_API_KEY')
        self.api_secret = os.getenv('DELTA_API_SECRET')
        self.base_url = os.getenv('DELTA_BASE_URL')
        
        # Validate credentials
        if not self.api_key:
            raise ValueError("DELTA_API_KEY not found in .env file")
        if not self.api_secret:
            raise ValueError("DELTA_API_SECRET not found in .env file")
        if not self.base_url:
            raise ValueError("DELTA_BASE_URL not found in .env file. Should be: https://cdn-ind.testnet.deltaex.org")
        
        print(f"Using API URL: {self.base_url}")
        
        self.client = DeltaRestClient(
            base_url=self.base_url,
            api_key=self.api_key,
            api_secret=self.api_secret
        )
        
        self.entry_time = os.getenv('ENTRY_TIME', '10:00')
        self.stop_loss_percent = float(os.getenv('STOP_LOSS_PERCENT', 50))
        self.timezone = pytz.timezone(os.getenv('TIMEZONE', 'Asia/Kolkata'))
        self.min_premium = float(os.getenv('MIN_PREMIUM', 100))  # NEW: Minimum premium requirement
        
        # Position tracking
        self.call_position = None
        self.put_position = None
        self.call_entry_price = None
        self.put_entry_price = None
        self.call_sl_price = None
        self.put_sl_price = None
        self.one_leg_hit_sl = False
        
        # Load existing positions if any
        self.load_positions()
        
        self.log("✓ Strategy initialized")
    
    def save_positions(self):
        """Save current positions to file"""
        import json
        
        position_data = {
            'call_position': self.call_position,
            'put_position': self.put_position,
            'call_entry_price': self.call_entry_price,
            'put_entry_price': self.put_entry_price,
            'call_sl_price': self.call_sl_price,
            'put_sl_price': self.put_sl_price,
            'one_leg_hit_sl': self.one_leg_hit_sl,
            'timestamp': datetime.now(self.timezone).isoformat()
        }
        
        data_dir = 'data'
        if not os.path.exists(data_dir):
            os.makedirs(data_dir)
        
        position_file = os.path.join(data_dir, 'current_positions.json')
        with open(position_file, 'w') as f:
            json.dump(position_data, f, indent=2)
    
    def load_positions(self):
        """Load positions from file if exists"""
        import json
        
        position_file = 'data/current_positions.json'
        if os.path.exists(position_file):
            try:
                with open(position_file, 'r') as f:
                    position_data = json.load(f)
                
                self.call_position = position_data.get('call_position')
                self.put_position = position_data.get('put_position')
                self.call_entry_price = position_data.get('call_entry_price')
                self.put_entry_price = position_data.get('put_entry_price')
                self.call_sl_price = position_data.get('call_sl_price')
                self.put_sl_price = position_data.get('put_sl_price')
                self.one_leg_hit_sl = position_data.get('one_leg_hit_sl', False)
                
                if self.call_position or self.put_position:
                    print(f"✓ Loaded existing positions from {position_data.get('timestamp')}")
            except Exception as e:
                print(f"Warning: Could not load positions: {e}")
    
    def clear_positions(self):
        """Clear position data"""
        position_file = 'data/current_positions.json'
        if os.path.exists(position_file):
            os.remove(position_file)
    
    def log(self, message, level="INFO"):
        """Log message with timestamp"""
        timestamp = datetime.now(self.timezone).strftime('%Y-%m-%d %H:%M:%S')
        log_msg = f"[{timestamp}] [{level}] {message}"
        print(log_msg)
        
        # Also write to file
        log_dir = 'logs'
        if not os.path.exists(log_dir):
            os.makedirs(log_dir)
        
        log_file = os.path.join(log_dir, f"strategy_{datetime.now(self.timezone).strftime('%Y%m%d')}.log")
        with open(log_file, 'a', encoding='utf-8') as f:
            f.write(log_msg + '\n')
    
    def get_current_time(self):
        """Get current time in IST"""
        return datetime.now(self.timezone)
    
    def is_entry_time(self):
        """
        Check if current time is entry time
        STRICT: Only allows entry during exact minute
        """
        current = self.get_current_time()
        entry_hour, entry_minute = map(int, self.entry_time.split(':'))
        
        # Only allow entry at EXACT time (10:00:00 to 10:00:59)
        is_correct_time = (current.hour == entry_hour and 
                          current.minute == entry_minute)
        
        if is_correct_time:
            # Also check we haven't already entered
            if self.call_position or self.put_position:
                return False  # Already have position
            
            self.log(f"✓ Entry time detected: {current.strftime('%H:%M:%S')}")
        
        return is_correct_time
    
    def get_btc_spot_price(self):
        """Get current BTC spot price"""
        try:
            ticker = self.client.get_ticker('BTCUSD')
            spot_price = float(ticker['spot_price'])
            self.log(f"BTC Spot Price: ${spot_price:,.2f}")
            return spot_price
        except Exception as e:
            self.log(f"Error fetching BTC price: {e}", "ERROR")
            return None
    
    def get_atm_strike(self, spot_price, strike_interval=200):
        """Calculate ATM strike price"""
        atm_strike = round(spot_price / strike_interval) * strike_interval
        self.log(f"ATM Strike calculated: ${atm_strike:,.0f} (Spot: ${spot_price:,.2f})")
        return atm_strike
    
    def get_todays_options(self):
        """Get all BTC options expiring today"""
        try:
            response = requests.get(
                f'{self.base_url}/v2/products',
                params={'contract_types': 'call_options,put_options'}
            )
            
            if response.status_code != 200:
                self.log(f"Failed to fetch products: {response.text}", "ERROR")
                return []
            
            data = response.json()
            products = data.get('result', [])
            
            # Filter for BTC options expiring today
            today = self.get_current_time().date()
            todays_options = []
            
            for p in products:
                if p.get('underlying_asset', {}).get('symbol') == 'BTC':
                    settlement = p.get('settlement_time')
                    if settlement:
                        exp_date = datetime.fromisoformat(settlement.replace('Z', '+00:00')).date()
                        if exp_date == today:
                            todays_options.append(p)
            
            self.log(f"Found {len(todays_options)} BTC options expiring today")
            return todays_options
            
        except Exception as e:
            self.log(f"Error fetching options: {e}", "ERROR")
            return []
    
    def find_atm_options(self, atm_strike):
        """Find ATM call and put options"""
        options = self.get_todays_options()
        
        call_option = None
        put_option = None
        
        for opt in options:
            strike = float(opt.get('strike_price', 0))
            if strike == atm_strike:
                if opt.get('contract_type') == 'call_options':
                    call_option = opt
                elif opt.get('contract_type') == 'put_options':
                    put_option = opt
        
        if call_option:
            self.log(f"✓ Found ATM Call: {call_option['symbol']} (ID: {call_option['id']})")
        else:
            self.log(f"✗ ATM Call not found for strike {atm_strike}", "WARNING")
        
        if put_option:
            self.log(f"✓ Found ATM Put: {put_option['symbol']} (ID: {put_option['id']})")
        else:
            self.log(f"✗ ATM Put not found for strike {atm_strike}", "WARNING")
        
        return call_option, put_option
    
    def get_option_price(self, product_id):
        """Get current market price for an option"""
        try:
            response = requests.get(f'{self.base_url}/v2/l2orderbook/{product_id}')
            
            if response.status_code == 200:
                data = response.json()
                buy_book = data.get('result', {}).get('buy', [])
                
                if buy_book:
                    # Best bid price (what we'll receive when selling)
                    best_bid = float(buy_book[0].get('price', 0))
                    return best_bid
            
            return None
            
        except Exception as e:
            self.log(f"Error fetching option price: {e}", "ERROR")
            return None
    
    def place_sell_order(self, product_id, size):
        """Place a sell order for an option"""
        try:
            self.log(f"Placing SELL order: Product {product_id}, Size {size}")
            
            # Use Delta REST client
            order = self.client.place_order(
                product_id=product_id,
                size=size,
                side='sell',
                order_type='market_order',
                limit_price='0.5'  # Market order with limit
            )
            
            if order.get('success'):
                result = order.get('result', {})
                avg_price = float(result.get('average_fill_price', 0))
                
                self.log(f"✓ Order placed successfully: {order}")
                return order, avg_price
            else:
                self.log(f"✗ Order failed: {order}", "ERROR")
                return None, None
                
        except Exception as e:
            self.log(f"Error placing sell order: {e}", "ERROR")
            import traceback
            traceback.print_exc()
            return None, None
    
    def place_stop_loss_order(self, product_id, size, stop_price, side='buy'):
        """
        Place a stop loss order on exchange
        IMPROVED: Checks if stop price makes sense before placing
        """
        try:
            # First, check current market price
            current_price = self.get_option_price(product_id)
            
            if not current_price:
                self.log("⚠️ Could not fetch current price for SL verification", "WARNING")
            elif side == 'buy' and current_price >= stop_price:
                self.log("!" * 70, "ERROR")
                self.log(f"❌ STOP LOSS ALREADY CROSSED!", "ERROR")
                self.log(f"   Current Price: ${current_price:.2f}", "ERROR")
                self.log(f"   Stop Loss: ${stop_price:.2f}", "ERROR")
                self.log(f"   Cannot place stop loss - would execute immediately!", "ERROR")
                self.log("!" * 70, "ERROR")
                return None
            
            self.log(f"Placing STOP LOSS order: Product {product_id}, Stop ${stop_price:.2f}")
            
            endpoint = "/v2/orders"
            method = "POST"
            timestamp = str(int(time.time()))
            
            payload = {
                "product_id": product_id,
                "size": size,
                "side": side,
                "limit_price": str(stop_price * 1.1),
                "stop_price": str(stop_price),
                "order_type": "stop_limit_order",
                "stop_order_type": "stop_loss_order",
                "reduce_only": True
            }
            
            payload_str = json.dumps(payload)
            
            # Create signature
            signature_string = method + timestamp + endpoint + payload_str
            signature = hmac.new(
                self.api_secret.encode('utf-8'),
                signature_string.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            headers = {
                'api-key': self.api_key,
                'signature': signature,
                'timestamp': timestamp,
                'Content-Type': 'application/json'
            }
            
            url = f"{self.base_url}{endpoint}"
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                order = response.json()
                if order.get('success'):
                    self.log(f"✓ Stop loss order placed successfully!")
                    self.log(f"  Order ID: {order['result']['id']}")
                    self.log(f"  Stop Price: ${stop_price:.2f}")
                    return order
                else:
                    self.log(f"✗ Stop loss order failed: {order.get('error')}", "ERROR")
                    return None
            else:
                self.log(f"✗ Stop loss order failed: {response.text}", "ERROR")
                return None
                
        except Exception as e:
            self.log(f"Error placing stop loss order: {e}", "ERROR")
            import traceback
            traceback.print_exc()
            return None
    
    def place_close_order(self, product_id, size=1):
        """
        Place a market buy order to close a short position
        FIXED: Always uses reduce_only to prevent opening new positions
        """
        try:
            self.log(f"Closing position: Product {product_id}, Size {size} (REDUCE ONLY)")
            
            endpoint = "/v2/orders"
            method = "POST"
            timestamp = str(int(time.time()))
            
            payload = {
                "product_id": product_id,
                "size": size,
                "side": "buy",
                "order_type": "market_order",
                "reduce_only": True
            }
            
            payload_str = json.dumps(payload)
            
            # Create signature
            signature_string = method + timestamp + endpoint + payload_str
            signature = hmac.new(
                self.api_secret.encode('utf-8'),
                signature_string.encode('utf-8'),
                hashlib.sha256
            ).hexdigest()
            
            headers = {
                'api-key': self.api_key,
                'signature': signature,
                'timestamp': timestamp,
                'Content-Type': 'application/json'
            }
            
            url = f"{self.base_url}{endpoint}"
            response = requests.post(url, headers=headers, json=payload)
            
            if response.status_code == 200:
                order = response.json()
                if order.get('success'):
                    result = order.get('result', {})
                    state = result.get('state')
                    
                    if state == 'closed':
                        self.log(f"✓ Position closed successfully")
                        return order
                    elif state == 'cancelled':
                        self.log("ℹ️ Position already closed (reduce-only cancelled)", "INFO")
                        return None
                    else:
                        self.log(f"✓ Close order placed: {order}")
                        return order
                else:
                    error_msg = order.get('error', {}).get('message', 'Unknown error')
                    if 'reduce' in error_msg.lower():
                        self.log("ℹ️ Position already closed", "INFO")
                    else:
                        self.log(f"✗ Position close failed: {error_msg}", "ERROR")
                    return None
            else:
                self.log(f"✗ Position close failed: {response.text}", "ERROR")
                return None
                
        except Exception as e:
            self.log(f"Error closing position: {e}", "ERROR")
            import traceback
            traceback.print_exc()
            return None
    
    def execute_entry(self, position_size=1):
        """Execute short straddle entry with premium check"""
        self.log("=" * 70)
        self.log("EXECUTING SHORT STRADDLE ENTRY")
        self.log("=" * 70)
        
        # Get current BTC price
        spot_price = self.get_btc_spot_price()
        if not spot_price:
            self.log("Failed to get BTC price, aborting entry", "ERROR")
            return False
        
        # Calculate ATM strike
        atm_strike = self.get_atm_strike(spot_price)
        
        # Find ATM options
        call_option, put_option = self.find_atm_options(atm_strike)
        
        if not call_option or not put_option:
            self.log("Could not find ATM options, aborting entry", "ERROR")
            return False
        
        # Sell ATM Call
        self.log("\n--- Selling ATM Call ---")
        call_order, call_price = self.place_sell_order(call_option['id'], position_size)
        
        if not call_order or not call_price:
            self.log("Failed to sell call option", "ERROR")
            return False
        
        # Sell ATM Put
        self.log("\n--- Selling ATM Put ---")
        put_order, put_price = self.place_sell_order(put_option['id'], position_size)
        
        if not put_order or not put_price:
            self.log("Failed to sell put option", "ERROR")
            # TODO: Close call position if put fails
            return False
        
        # PREMIUM CHECK
        if call_price < self.min_premium or put_price < self.min_premium:
            self.log("\n" + "!" * 70, "ERROR")
            self.log("❌ PREMIUMS TOO LOW - ABORTING ENTRY", "ERROR")
            self.log("!" * 70, "ERROR")
            self.log(f"Call Premium: ${call_price:.2f} (Min: ${self.min_premium:.2f})")
            self.log(f"Put Premium: ${put_price:.2f} (Min: ${self.min_premium:.2f})")
            self.log("Risk/Reward is unfavorable. Closing positions...")
            
            # Close both positions immediately
            self.place_close_order(call_option['id'], position_size)
            self.place_close_order(put_option['id'], position_size)
            
            self.log("=" * 70)
            return False
        
        # Store position data
        self.call_position = call_option
        self.call_entry_price = call_price
        self.call_sl_price = call_price * (1 + self.stop_loss_percent / 100)
        self.log(f"✓ Call Entry: ${call_price:.2f}, SL: ${self.call_sl_price:.2f}")
        
        self.put_position = put_option
        self.put_entry_price = put_price
        self.put_sl_price = put_price * (1 + self.stop_loss_percent / 100)
        self.log(f"✓ Put Entry: ${put_price:.2f}, SL: ${self.put_sl_price:.2f}")
        
        # Place stop loss orders
        self.log("\n--- Placing Stop Loss Orders ---")
        
        call_sl_order = self.place_stop_loss_order(
            product_id=call_option['id'],
            size=position_size,
            stop_price=self.call_sl_price,
            side='buy'
        )
        if not call_sl_order:
            self.log(f"⚠ Call SL order failed - position unprotected!", "WARNING")
        
        put_sl_order = self.place_stop_loss_order(
            product_id=put_option['id'],
            size=position_size,
            stop_price=self.put_sl_price,
            side='buy'
        )
        if not put_sl_order:
            self.log(f"⚠ Put SL order failed - position unprotected!", "WARNING")
        
        # Calculate max profit and breakevens
        max_profit = call_price + put_price
        upper_be = atm_strike + max_profit
        lower_be = atm_strike - max_profit
        
        self.log("\n" + "=" * 70)
        self.log("SHORT STRADDLE OPENED SUCCESSFULLY")
        self.log("=" * 70)
        self.log(f"Strike: ${atm_strike:,.0f}")
        self.log(f"Call Premium: ${call_price:.2f}")
        self.log(f"Put Premium: ${put_price:.2f}")
        self.log(f"Max Profit: ${max_profit:.2f}")
        self.log(f"Upper Breakeven: ${upper_be:,.2f}")
        self.log(f"Lower Breakeven: ${lower_be:,.2f}")
        self.log("=" * 70)
        
        # Save positions to file
        self.save_positions()
        
        return True
    
    def check_stop_loss(self):
        """Monitor positions and check stop loss"""
        if not self.call_position and not self.put_position:
            return
        
        try:
            # Get current prices
            call_current = None
            put_current = None
            
            if self.call_position:
                call_current = self.get_option_price(self.call_position['id'])
            
            if self.put_position:
                put_current = self.get_option_price(self.put_position['id'])
            
            if not call_current and not put_current:
                self.log("Could not fetch current prices", "WARNING")
                return
            
            # Calculate P&L
            call_pnl = 0
            put_pnl = 0
            
            if self.call_position and call_current and self.call_entry_price:
                call_pnl = self.call_entry_price - call_current
                call_pnl_pct = (call_pnl / self.call_entry_price) * 100
            else:
                call_pnl_pct = 0
            
            if self.put_position and put_current and self.put_entry_price:
                put_pnl = self.put_entry_price - put_current
                put_pnl_pct = (put_pnl / self.put_entry_price) * 100
            else:
                put_pnl_pct = 0
            
            total_pnl = call_pnl + put_pnl
            
            if self.call_entry_price and self.put_entry_price:
                total_pnl_pct = (total_pnl / (self.call_entry_price + self.put_entry_price)) * 100
            else:
                total_pnl_pct = 0
            
            # Display position status
            self.log("=" * 70)
            self.log("POSITION STATUS")
            self.log("=" * 70)
            
            if self.call_position and call_current:
                self.log(f"Call: Entry ${self.call_entry_price:.2f} | Current ${call_current:.2f} | P&L: ${call_pnl:+.2f} ({call_pnl_pct:+.1f}%)")
                self.log(f"      SL: ${self.call_sl_price:.2f}")
            
            if self.put_position and put_current:
                self.log(f"Put:  Entry ${self.put_entry_price:.2f} | Current ${put_current:.2f} | P&L: ${put_pnl:+.2f} ({put_pnl_pct:+.1f}%)")
                self.log(f"      SL: ${self.put_sl_price:.2f}")
            
            self.log(f"Total P&L: ${total_pnl:+.2f} ({total_pnl_pct:+.1f}%)")
            self.log("=" * 70)
            
            # Check Call SL
            if self.call_position and call_current and call_current >= self.call_sl_price and not self.one_leg_hit_sl:
                self.log("\n" + "!" * 70, "WARNING")
                self.log("⚠ CALL STOP LOSS TRIGGERED!", "WARNING")
                self.log("!" * 70, "WARNING")
                
                close_result = self.place_close_order(self.call_position['id'], size=1)
                
                if close_result:
                    self.log(f"✓ Call position closed at ${call_current:.2f}", "WARNING")
                    self.log(f"  Loss on Call: ${call_pnl:.2f} ({call_pnl_pct:.1f}%)", "WARNING")
                    
                    self.put_sl_price = self.put_entry_price
                    self.one_leg_hit_sl = True
                    self.call_position = None
                    
                    self.log(f"✓ Put SL moved to BREAKEVEN: ${self.put_sl_price:.2f}")
                    self.log("=" * 70)
                    
                    self.save_positions()
                else:
                    self.log("✗ Failed to close call position!", "ERROR")
            
            # Check Put SL
            elif self.put_position and put_current and put_current >= self.put_sl_price and not self.one_leg_hit_sl:
                self.log("\n" + "!" * 70, "WARNING")
                self.log("⚠ PUT STOP LOSS TRIGGERED!", "WARNING")
                self.log("!" * 70, "WARNING")
                
                close_result = self.place_close_order(self.put_position['id'], size=1)
                
                if close_result:
                    self.log(f"✓ Put position closed at ${put_current:.2f}", "WARNING")
                    self.log(f"  Loss on Put: ${put_pnl:.2f} ({put_pnl_pct:.1f}%)", "WARNING")
                    
                    self.call_sl_price = self.call_entry_price
                    self.one_leg_hit_sl = True
                    self.put_position = None
                    
                    self.log(f"✓ Call SL moved to BREAKEVEN: ${self.call_sl_price:.2f}")
                    self.log("=" * 70)
                    
                    self.save_positions()
                else:
                    self.log("✗ Failed to close put position!", "ERROR")
            
            # Check breakeven SL if one leg already hit
            elif self.one_leg_hit_sl:
                if self.call_position and call_current and call_current >= self.call_sl_price:
                    self.log("⚠ Call reached breakeven SL - Closing", "WARNING")
                    close_result = self.place_close_order(self.call_position['id'], size=1)
                    if close_result:
                        self.call_position = None
                        self.log("✓ Call position closed at breakeven")
                        self.save_positions()
                
                if self.put_position and put_current and put_current >= self.put_sl_price:
                    self.log("⚠ Put reached breakeven SL - Closing", "WARNING")
                    close_result = self.place_close_order(self.put_position['id'], size=1)
                    if close_result:
                        self.put_position = None
                        self.log("✓ Put position closed at breakeven")
                        self.save_positions()
            
        except Exception as e:
            self.log(f"Error checking stop loss: {e}", "ERROR")
            import traceback
            traceback.print_exc()
    
    def run(self):
        """Main strategy loop"""
        self.log("=" * 70)
        self.log("SHORT STRADDLE STRATEGY STARTED")
        self.log("=" * 70)
        self.log(f"Entry Time: {self.entry_time} IST")
        self.log(f"Stop Loss: {self.stop_loss_percent}%")
        self.log(f"Minimum Premium: ${self.min_premium}")
        self.log("=" * 70)
        
        try:
            while True:
                current_time = self.get_current_time()
                
                # Check if it's entry time and no positions
                if self.is_entry_time() and not self.call_position and not self.put_position:
                    self.execute_entry()
                
                # Monitor positions if open
                if self.call_position or self.put_position:
                    self.check_stop_loss()
                
                # Sleep for 60 seconds
                time.sleep(60)
                
        except KeyboardInterrupt:
            self.log("\n" + "=" * 70)
            self.log("Strategy stopped by user")
            self.log("=" * 70)


# For testing
if __name__ == "__main__":
    strategy = ShortStraddleStrategy()
    
    # Test entry execution
    print("\n🧪 Testing entry execution...")
    strategy.execute_entry(position_size=1)