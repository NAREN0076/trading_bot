import os
from datetime import datetime, timedelta
import pytz
from dotenv import load_dotenv
from pathlib import Path

# Load environment variables - try multiple paths
env_paths = [
    Path(__file__).parent.parent / 'config' / '.env',  # From src/utils.py
    Path('config/.env'),  # Relative path
    Path('.env'),  # Root directory
]

for env_path in env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        break


def get_ist_time():
    """
    Get current time in IST timezone
    """
    ist = pytz.timezone(os.getenv('TIMEZONE', 'Asia/Kolkata'))
    return datetime.now(ist)


def is_entry_time():
    """
    Check if current time matches entry time (10:00 AM IST)
    """
    current_time = get_ist_time()
    entry_time_str = os.getenv('ENTRY_TIME', '10:00')
    entry_hour, entry_minute = map(int, entry_time_str.split(':'))
    
    return (current_time.hour == entry_hour and 
            current_time.minute == entry_minute)


def get_atm_strike(spot_price, strike_interval=500):
    """
    Calculate ATM (At-The-Money) strike price
    
    Args:
        spot_price: Current price of underlying
        strike_interval: Strike price interval (default 500 for BTC)
    
    Returns:
        ATM strike price rounded to nearest interval
    """
    return round(spot_price / strike_interval) * strike_interval


def calculate_stop_loss(entry_price, sl_percent=50):
    """
    Calculate stop loss price
    
    Args:
        entry_price: Entry price (premium received)
        sl_percent: Stop loss percentage (default 50%)
    
    Returns:
        Stop loss price
    """
    return entry_price * (1 + sl_percent / 100)


def calculate_pnl(entry_price, current_price, quantity, position_type='short'):
    """
    Calculate profit/loss for a position
    
    Args:
        entry_price: Entry price (premium)
        current_price: Current market price
        quantity: Number of contracts
        position_type: 'short' or 'long'
    
    Returns:
        P&L amount
    """
    if position_type == 'short':
        # For short: profit when price decreases
        pnl = (entry_price - current_price) * quantity
    else:
        # For long: profit when price increases
        pnl = (current_price - entry_price) * quantity
    
    return pnl


def calculate_pnl_percent(entry_price, current_price, position_type='short'):
    """
    Calculate P&L percentage
    
    Args:
        entry_price: Entry price
        current_price: Current price
        position_type: 'short' or 'long'
    
    Returns:
        P&L percentage
    """
    if entry_price == 0:
        return 0
    
    if position_type == 'short':
        pnl_percent = ((entry_price - current_price) / entry_price) * 100
    else:
        pnl_percent = ((current_price - entry_price) / entry_price) * 100
    
    return pnl_percent


def filter_options_by_expiry(products, expiry_date=None):
    """
    Filter options by expiry date
    
    Args:
        products: List of product contracts
        expiry_date: Target expiry date (default: today)
    
    Returns:
        Filtered list of options expiring on target date
    """
    if expiry_date is None:
        expiry_date = get_ist_time().date()
    
    filtered = []
    for product in products:
        if product.get('contract_type') in ['call_options', 'put_options']:
            # Parse settlement time
            settlement_time = product.get('settlement_time')
            if settlement_time:
                product_date = datetime.fromisoformat(settlement_time.replace('Z', '+00:00')).date()
                if product_date == expiry_date:
                    filtered.append(product)
    
    return filtered


def find_atm_options(options, atm_strike):
    """
    Find ATM call and put options for given strike
    
    Args:
        options: List of option contracts
        atm_strike: ATM strike price
    
    Returns:
        Tuple of (call_option, put_option) dictionaries
    """
    call_option = None
    put_option = None
    
    for option in options:
        strike = option.get('strike_price')
        if strike == str(atm_strike):
            if option.get('contract_type') == 'call_options':
                call_option = option
            elif option.get('contract_type') == 'put_options':
                put_option = option
    
    return call_option, put_option


def log_message(message, log_type='INFO'):
    """
    Log message with timestamp
    
    Args:
        message: Message to log
        log_type: Type of log (INFO, WARNING, ERROR)
    """
    timestamp = get_ist_time().strftime('%Y-%m-%d %H:%M:%S')
    log_entry = f"[{timestamp}] [{log_type}] {message}"
    print(log_entry)
    
    # Also write to log file
    log_dir = 'logs'
    if not os.path.exists(log_dir):
        os.makedirs(log_dir)
    
    log_file = os.path.join(log_dir, f"trading_log_{get_ist_tim