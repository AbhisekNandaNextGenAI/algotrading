from typing import List, Dict, Any
from strategies.base import BaseStrategy
from engine.types import MarketEvent, OrderIntent, FillEvent, OrderSide, OrderType, TradeRole

class BasisTradingStrategy(BaseStrategy):
    def __init__(self, strategy_id: str, config: Dict[str, Any]):
        super().__init__(strategy_id, config)
        self.spot_symbol = config.get("spot_symbol")
        self.future_symbol = config.get("future_symbol") # Dated future e.g. BTC-USDT-251231
        self.target_basis_pct = config.get("target_basis", 0.02) # 2% annualized? or flat
        
        self.spot_price = 0.0
        self.future_price = 0.0
        self.pending_intents = []
        
    def on_market_event(self, event: MarketEvent):
        if event.symbol == self.spot_symbol:
            self.spot_price = float(event.data.get('last', 0))
        elif event.symbol == self.future_symbol:
            self.future_price = float(event.data.get('last', 0))
            
        self.check_basis()
        
    def check_basis(self):
        if self.spot_price == 0 or self.future_price == 0:
            return
            
        # Basis = Future - Spot
        # We want to sell Future (high) and buy Spot (low) if Basis is high (Contango)
        basis = self.future_price - self.spot_price
        basis_pct = basis / self.spot_price
        
        # Logic similar to Arb but focusing on capturing the premium until expiry
        # Placeholder logic
        pass

    def generate_intents(self) -> List[OrderIntent]:
        return []

    def on_fill(self, event: FillEvent):
        pass
