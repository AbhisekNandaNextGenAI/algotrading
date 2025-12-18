from typing import List, Dict, Any
from strategies.base import BaseStrategy
from engine.types import MarketEvent, OrderIntent, FillEvent, OrderSide, OrderType, TradeRole

class SpotFuturesArbitrage(BaseStrategy):
    def __init__(self, strategy_id: str, config: Dict[str, Any]):
        super().__init__(strategy_id, config)
        self.spot_symbol = config.get("spot_symbol")
        self.perp_symbol = config.get("perp_symbol")
        self.funding_threshold = config.get("funding_threshold", 0.0001) # 0.01%
        self.size_usd = config.get("size_usd", 1000.0)
        
        self.current_funding_rate = 0.0
        self.spot_price = 0.0
        self.perp_price = 0.0
        
        self.pending_intents = []
        self.position_open = False

    def on_market_event(self, event: MarketEvent):
        # Update Prices
        if event.symbol == self.spot_symbol:
            self.spot_price = float(event.data.get('last', 0))
        elif event.symbol == self.perp_symbol:
            self.perp_price = float(event.data.get('last', 0))
            self.current_funding_rate = float(event.data.get('fundingRate', 0))
            
        self.check_signal()

    def check_signal(self):
        if self.spot_price == 0 or self.perp_price == 0:
            return
            
        # Entry: High Positive Funding -> Short Perp, Long Spot
        if not self.position_open and self.current_funding_rate > self.funding_threshold:
            print(f"Funding Arb Signal: Rate {self.current_funding_rate*100:.4f}% > Threshold")
            
            qty = self.size_usd / self.spot_price
            
            # Long Spot
            self.pending_intents.append(OrderIntent(
                strategy_id=self.strategy_id,
                symbol=self.spot_symbol,
                side=OrderSide.BUY,
                quantity=qty,
                price=None,
                order_type=OrderType.MARKET,
                role=TradeRole.ENTRY
            ))
            
            # Short Perp
            self.pending_intents.append(OrderIntent(
                strategy_id=self.strategy_id,
                symbol=self.perp_symbol,
                side=OrderSide.SELL,
                quantity=qty,
                price=None,
                order_type=OrderType.MARKET,
                role=TradeRole.HEDGE
            ))
            self.position_open = True
            
        # Exit: Funding drops / Negative (Not implemented fully)

    def generate_intents(self) -> List[OrderIntent]:
        intents = self.pending_intents[:]
        self.pending_intents.clear()
        return intents

    def on_fill(self, event: FillEvent):
        pass
