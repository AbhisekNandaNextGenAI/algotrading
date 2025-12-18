from typing import List, Dict, Any
from strategies.base import BaseStrategy
from engine.types import MarketEvent, OrderIntent, FillEvent, OrderSide, OrderType, TradeRole

class TrendFollowingStrategy(BaseStrategy):
    def __init__(self, strategy_id: str, config: Dict[str, Any]):
        super().__init__(strategy_id, config)
        self.symbol = config.get("symbol")
        self.ema_fast = config.get("ema_fast", 9)
        self.ema_slow = config.get("ema_slow", 21)
        
        # State
        self.prices = []
        self.position_side = None # 'long', 'short', None
        self.pending_intents = []
        
    def on_market_event(self, event: MarketEvent):
        if event.symbol != self.symbol:
            return
            
        price = float(event.data.get('last', 0))
        self.prices.append(price)
        
        if len(self.prices) > self.ema_slow + 5:
            self.prices.pop(0) # Keep buffer
            
        self.calculate_signal()
        
    def calculate_signal(self):
        if len(self.prices) < self.ema_slow:
            return
            
        # Simple EMA calculation on list (inefficient but works for verify)
        import pandas as pd
        s = pd.Series(self.prices)
        fast = s.ewm(span=self.ema_fast, adjust=False).mean().iloc[-1]
        slow = s.ewm(span=self.ema_slow, adjust=False).mean().iloc[-1]
        
        last_price = self.prices[-1]
        
        # Golden Cross
        if fast > slow and self.position_side != 'long':
            print("Trend: Golden Cross -> LONG")
            # Close Short if any
            if self.position_side == 'short':
                self.close_position()
            
            # Open Long
            self.pending_intents.append(OrderIntent(
                strategy_id=self.strategy_id,
                symbol=self.symbol,
                side=OrderSide.BUY,
                quantity=0.1, # placeholder
                price=None,
                order_type=OrderType.MARKET,
                role=TradeRole.ENTRY
            ))
            self.position_side = 'long'
            
        # Death Cross
        elif fast < slow and self.position_side != 'short':
             print("Trend: Death Cross -> SHORT")
             if self.position_side == 'long':
                 self.close_position()
                 
             # Open Short (if allowed) or just exit
             self.position_side = 'neutral' 

    def close_position(self):
        # Generate exit intent
        pass

    def generate_intents(self) -> List[OrderIntent]:
        intents = self.pending_intents[:]
        self.pending_intents.clear()
        return intents

    def on_fill(self, event: FillEvent):
        pass
