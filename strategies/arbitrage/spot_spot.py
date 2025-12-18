from typing import List, Dict, Any
from strategies.base import BaseStrategy
from engine.types import MarketEvent, OrderIntent, FillEvent, OrderSide, OrderType, TradeRole

class SpotSpotArbitrage(BaseStrategy):
    def __init__(self, strategy_id: str, config: Dict[str, Any]):
        super().__init__(strategy_id, config)
        self.symbol_a = config.get("symbol_a") # e.g., "BTC-USDT" (Exchange A)
        self.symbol_b = config.get("symbol_b") # e.g., "BTC-USDT" (Exchange B)
        # Note: In real world, symbols might be "BINANCE:BTC-USDT" vs "BLOFIN:BTC-USDT"
        # Since we use normalized symbols, we need to know which exchange is which.
        # But MarketEvent usually has 'exchange' field.
        
        self.min_spread_pct = config.get("min_spread_pct", 0.002) # 0.2%
        self.trade_amount = config.get("trade_amount", 100.0) # USD
        
        self.prices = {} # {symbol_exchange: price}
        self.pending_intents = []

    def on_market_event(self, event: MarketEvent):
        # Key by exchange+symbol
        key = f"{event.exchange}:{event.symbol}"
        price = float(event.data.get('last', 0))
        if price > 0:
            self.prices[key] = price
            self.check_arbitrage()
            
    def check_arbitrage(self):
        # Need prices for both
        # This implementation assumes we have configs like "exchange_a" and "exchange_b"
        ex_a = self.config.get("exchange_a")
        ex_b = self.config.get("exchange_b")
        sym = self.config.get("symbol") # Common symbol
        
        key_a = f"{ex_a}:{sym}"
        key_b = f"{ex_b}:{sym}"
        
        if key_a not in self.prices or key_b not in self.prices:
            return
            
        p_a = self.prices[key_a]
        p_b = self.prices[key_b]
        
        # Calculate spread
        # If A > B: Buy B, Sell A
        # If B > A: Buy A, Sell B
        
        spread = 0.0
        buy_key = ""
        sell_key = ""
        buy_price = 0.0
        
        if p_a > p_b:
            spread = (p_a - p_b) / p_b
            buy_key = key_b
            sell_key = key_a
            buy_price = p_b
        else:
            spread = (p_b - p_a) / p_a
            buy_key = key_a
            sell_key = key_b
            buy_price = p_a
            
        if spread > self.min_spread_pct:
            print(f"Arb Opportunity! Spread: {spread*100:.2f}% | Buy {buy_key} Sell {sell_key}")
            
            # Generate Intents (Atomic? ideally)
            qty = self.trade_amount / buy_price
            
            # Buy Intent
            # Buy Intent
            self.pending_intents.append(OrderIntent(
                strategy_id=self.strategy_id,
                # Removed duplicate symbol=sym
                symbol=buy_key, # "BINANCE:BTC-USDT"
                side=OrderSide.BUY,
                quantity=qty,
                price=None, # Market
                order_type=OrderType.MARKET,
                role=TradeRole.ENTRY
            ))
            
            # Sell Intent
            self.pending_intents.append(OrderIntent(
                strategy_id=self.strategy_id,
                symbol=sell_key,
                side=OrderSide.SELL,
                quantity=qty,
                price=None,
                order_type=OrderType.MARKET,
                role=TradeRole.ENTRY
            ))

    def generate_intents(self) -> List[OrderIntent]:
        intents = self.pending_intents[:]
        self.pending_intents.clear()
        return intents

    def on_fill(self, event: FillEvent):
        pass # Log fill
