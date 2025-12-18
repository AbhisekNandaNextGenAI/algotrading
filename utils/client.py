import ccxt
import time
from config import Config

class BlofinClient:
    def __init__(self, simulation=False):
        self.simulation = simulation
        self.valid_creds = Config.validate()
        
        config = {
            'enableRateLimit': True,
            'options': {'defaultType': 'swap'}
        }
        
        if self.valid_creds:
            config.update({
                'apiKey': Config.BLOFIN_API_KEY,
                'secret': Config.BLOFIN_API_SECRET,
                'password': Config.BLOFIN_PASSPHRASE,
            })
            
        self.exchange = ccxt.blofin(config)
        if self.simulation:
            print("[SIMULATION MODE] Orders will NOT be placed.")
        
    def get_ticker(self, symbol):
        return self.exchange.fetch_ticker(symbol)
        
    def get_balance(self):
        if self.simulation or not self.valid_creds:
             return {'total': {'USDT': 10000}, 'free': {'USDT': 10000}} # Mock balance
        return self.exchange.fetch_balance()
        
    def place_order(self, symbol, side, type, quantity, price=None, params={}):
        if self.simulation:
            print(f"([SIMULATION] {side.upper()} {symbol} {type} {quantity} @ {price if price else 'MKT'})")
            # Return a mock order object structure acceptable by strategies
            return {
                'id': f'sim_order_{int(time.time()*1000)}',
                'symbol': symbol,
                'type': type,
                'side': side,
                'amount': quantity,
                'price': price,
                'status': 'closed',
                'filled': quantity,
                'average': price if price else 0
            }
        return self.exchange.create_order(symbol, type, side, quantity, price, params)
        
    def get_open_orders(self, symbol=None):
        return self.exchange.fetch_open_orders(symbol)
        
    def cancel_order(self, order_id, symbol=None):
        return self.exchange.cancel_order(order_id, symbol)
        
    def get_candles(self, symbol, timeframe='1h', limit=100):
        return self.exchange.fetch_ohlcv(symbol, timeframe, limit=limit)
    
    def get_funding_rate(self, symbol):
        return self.exchange.fetch_funding_rate(symbol)
    
    def get_order(self, order_id, symbol):
        """Fetch a specific order by ID"""
        return self.exchange.fetch_order(order_id, symbol)
    
    def get_my_trades(self, symbol, since=None, limit=50):
        """Fetch recent trades for a symbol"""
        return self.exchange.fetch_my_trades(symbol, since=since, limit=limit)
