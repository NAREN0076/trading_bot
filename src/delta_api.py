import requests
import hmac
import hashlib
import time
import json
from datetime import datetime
from dotenv import load_dotenv
import os
from pathlib import Path

# Load environment variables - try multiple paths
env_paths = [
    Path(__file__).parent.parent / 'config' / '.env',  # From src/delta_api.py
    Path('config/.env'),  # Relative path
    Path('.env'),  # Root directory
]

env_loaded = False
for env_path in env_paths:
    if env_path.exists():
        load_dotenv(env_path)
        env_loaded = True
        print(f"✓ Loaded .env from: {env_path.absolute()}")
        break

if not env_loaded:
    print("⚠ Warning: .env file not found in any expected location")
    print("Searched locations:")
    for path in env_paths:
        print(f"  - {path.absolute()}")

class DeltaExchangeAPI:
    """
    Delta Exchange API wrapper for trading operations
    """
    
    def __init__(self):
        self.api_key = os.getenv('DELTA_API_KEY')
        self.api_secret = os.getenv('DELTA_API_SECRET')
        self.base_url = os.getenv('DELTA_BASE_URL')
        
        if not all([self.api_key, self.api_secret, self.base_url]):
            raise ValueError("Missing API credentials in .env file")
    
    def _generate_signature(self, method, endpoint, payload=''):
        """
        Generate HMAC signature for authenticated requests
        """
        timestamp = str(int(time.time()))
        
        # Create signature string
        signature_data = method + timestamp + endpoint + payload
        
        # Generate HMAC SHA256 signature
        signature = hmac.new(
            self.api_secret.encode('utf-8'),
            signature_data.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        return signature, timestamp
    
    def _make_request(self, method, endpoint, payload=None, auth_required=False):
        """
        Make HTTP request to Delta Exchange API
        """
        url = f"{self.base_url}{endpoint}"
        headers = {
            'Content-Type': 'application/json',
            'Accept': 'application/json'
        }
        
        # Add authentication headers if required
        if auth_required:
            payload_str = json.dumps(payload) if payload else ''
            signature, timestamp = self._generate_signature(method, endpoint, payload_str)
            
            headers['api-key'] = self.api_key
            headers['signature'] = signature
            headers['timestamp'] = timestamp
        
        try:
            if method == 'GET':
                response = requests.get(url, headers=headers, params=payload)
            elif method == 'POST':
                response = requests.post(url, headers=headers, json=payload)
            else:
                raise ValueError(f"Unsupported method: {method}")
            
            response.raise_for_status()
            return response.json()
        
        except requests.exceptions.RequestException as e:
            print(f"API Request Error: {e}")
            if hasattr(e.response, 'text'):
                print(f"Response: {e.response.text}")
            return None
    
    def get_ticker(self, symbol):
        """
        Get current ticker information for a symbol
        """
        endpoint = f"/v2/tickers/{symbol}"
        return self._make_request('GET', endpoint)
    
    def get_products(self, contract_types=None):
        """
        Get all available products/contracts
        contract_types: list of types like ['call_options', 'put_options']
        """
        endpoint = "/v2/products"
        params = {}
        if contract_types:
            params['contract_types'] = ','.join(contract_types)
        
        return self._make_request('GET', endpoint, payload=params)
    
    def get_orderbook(self, symbol):
        """
        Get order book for a specific symbol
        """
        endpoint = f"/v2/l2orderbook/{symbol}"
        return self._make_request('GET', endpoint)
    
    def get_wallet_balance(self):
        """
        Get wallet balance (requires authentication)
        """
        endpoint = "/v2/wallet/balances"
        return self._make_request('GET', endpoint, auth_required=True)
    
    def place_order(self, product_id, size, side, order_type='market', limit_price=None):
        """
        Place an order
        
        Args:
            product_id: Product/contract ID
            size: Order size (number of contracts)
            side: 'buy' or 'sell'
            order_type: 'market' or 'limit'
            limit_price: Required if order_type is 'limit'
        """
        endpoint = "/v2/orders"
        
        payload = {
            "product_id": product_id,
            "size": size,
            "side": side,
            "order_type": order_type
        }
        
        if order_type == 'limit' and limit_price:
            payload['limit_price'] = str(limit_price)
        
        return self._make_request('POST', endpoint, payload=payload, auth_required=True)
    
    def get_positions(self):
        """
        Get all open positions
        """
        endpoint = "/v2/positions"
        return self._make_request('GET', endpoint, auth_required=True)
    
    def get_orders(self, state='open'):
        """
        Get orders by state (open, closed, etc.)
        """
        endpoint = "/v2/orders"
        params = {'state': state}
        return self._make_request('GET', endpoint, payload=params, auth_required=True)


# Test function
def test_connection():
    """
    Test Delta Exchange API connection
    """
    print("=" * 60)
    print("Testing Delta Exchange API Connection")
    print("=" * 60)
    
    try:
        api = DeltaExchangeAPI()
        print("✓ API client initialized successfully")
        
        # Test 1: Get BTC ticker
        print("\n📊 Fetching BTCUSD ticker...")
        ticker = api.get_ticker('BTCUSD')
        
        if ticker and ticker.get('success'):
            result = ticker.get('result', {})
            print(f"✓ Current BTC Price: ${result.get('close', 'N/A')}")
            print(f"  24h High: ${result.get('high', 'N/A')}")
            print(f"  24h Low: ${result.get('low', 'N/A')}")
            print(f"  24h Volume: {result.get('volume', 'N/A')}")
        else:
            print("✗ Failed to fetch ticker")
        
        # Test 2: Get wallet balance (requires auth)
        print("\n💰 Fetching wallet balance...")
        balance = api.get_wallet_balance()
        
        if balance and balance.get('success'):
            print("✓ Wallet balance fetched successfully")
            balances = balance.get('result', [])
            for bal in balances[:3]:  # Show first 3 assets
                asset = bal.get('asset_symbol', 'Unknown')
                available = bal.get('available_balance', 0)
                print(f"  {asset}: {available}")
        else:
            print("✗ Failed to fetch wallet balance (check API credentials)")
        
        print("\n" + "=" * 60)
        print("✓ Connection test completed!")
        print("=" * 60)
        
        return True
        
    except Exception as e:
        print(f"\n✗ Error during connection test: {e}")
        return False


if __name__ == "__main__":
    # Run test when file is executed directly
    test_connection()