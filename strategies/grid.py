from typing import List, Dict, Any, Deque
from collections import deque
from strategies.base import BaseStrategy
from engine.types import MarketEvent, OrderIntent, FillEvent, OrderSide, OrderType, TradeRole

class GridStrategy(BaseStrategy):
    def __init__(self, strategy_id: str, config: Dict[str, Any]):
        super().__init__(strategy_id, config)
        self.symbol = config.get("symbol", "BTC-USDT")
        self.lower_price = config.get("lower_price", 0.0)
        self.upper_price = config.get("upper_price", 0.0)
        self.grid_levels = config.get("grid_levels", 10)
        self.amount_per_grid = config.get("amount_per_grid", 10.0)
        
        self.step = (self.upper_price - self.lower_price) / self.grid_levels if self.grid_levels > 0 else 0
        
        # State
        self.open_positions: Deque[Dict] = deque() # [{'price': float, 'qty': float}]
        self.pending_intents: List[OrderIntent] = []
        
        # Logic Flags
        self.initialized = False
        self.current_price = 0.0
        
    def setup(self):
        """Initial grid setup"""
        if self.step == 0 or self.current_price == 0:
            return

        half = self.grid_levels // 2
        
        # Create initial buy/sell structure around current price
        # For simplicity in event-driven: we just emit intents if market is within range
        # and we don't have positions.
        
        # Generate initial buy orders below current price
        for i in range(1, half + 1):
            buy_price = self.current_price - i * self.step
            if buy_price >= self.lower_price:
                self.pending_intents.append(OrderIntent(
                    strategy_id=self.strategy_id,
                    symbol=self.symbol,
                    side=OrderSide.BUY,
                    quantity=self.amount_per_grid / buy_price,
                    price=buy_price,
                    order_type=OrderType.LIMIT,
                    role=TradeRole.ENTRY
                ))
                
        # Generate initial sell orders above current price (only if we had inventory? 
        # typically grid starts neutral or with seed inventory. 
        # Standard Grid: Buys below, Sells above IF we have held assets.
        # Assuming Long-Only Grid starting with USDT: Only Buys below.)
        
        # If we assume "Neutral Grid" (Long/Short), we would place Sells too.
        # But for Spot Grid, we can only sell what we have.
        # Let's assume we start efficiently: Place BUYS.
        
        self.initialized = True
        print(f"Grid {self.strategy_id} Initialized. Generated {len(self.pending_intents)} entry intents.")

    def on_market_event(self, event: MarketEvent):
        if event.symbol != self.symbol:
            return
            
        price = event.data.get('last')
        if not price:
            return
            
        self.current_price = float(price)
        
        if not self.initialized:
            self.setup()
            
        # Logic: Monitor price for dynamic adjustments (not fully implemented in v1 refactor)
        # Check bounds
        if self.upper_price <= self.lower_price:
            print(f"Grid {self.strategy_id} Configuration Error: Invalid Bounds.")
            return

        # Check bounds
        if self.current_price < self.lower_price or self.current_price > self.upper_price:
            # Throttle or just print less frequently? For now, we'll just indicate it cleanly.
            # print(f"Grid {self.strategy_id} Out of Bounds ({self.current_price})")
            return
            
    def generate_intents(self) -> List[OrderIntent]:
        # Return any pending intents created by logic
        intents = self.pending_intents[:]
        self.pending_intents.clear()
        return intents

    def on_fill(self, event: FillEvent):
        if event.symbol != self.symbol:
            return
            
        # Update State
        if event.side == OrderSide.BUY:
            # We bought. Place a SELL order higher (step above)
            sell_price = event.price + self.step
            sell_qty = event.quantity # minus fees? usually handle fees separately
            
            self.open_positions.append({'price': event.price, 'qty': event.quantity})
            
            if sell_price <= self.upper_price:
                intent = OrderIntent(
                    strategy_id=self.strategy_id,
                    symbol=self.symbol,
                    side=OrderSide.SELL,
                    quantity=sell_qty,
                    price=sell_price,
                    order_type=OrderType.LIMIT,
                    role=TradeRole.EXIT
                )
                self.pending_intents.append(intent)
                
            # Replenish Buy order lower (step below)
            buy_price = event.price - self.step
            if buy_price >= self.lower_price:
                intent = OrderIntent(
                    strategy_id=self.strategy_id,
                    symbol=self.symbol,
                    side=OrderSide.BUY,
                    quantity=self.amount_per_grid / buy_price,
                    price=buy_price,
                    order_type=OrderType.LIMIT,
                    role=TradeRole.ENTRY
                )
                self.pending_intents.append(intent)

        elif event.side == OrderSide.SELL:
            # We sold. Position closed.
            # Grid logic: Place a BUY order lower (at the original buy price this sell came from, or step below)
            # Typically: Sell @ P, Buy back @ P - step.
            
            if self.open_positions:
                # Remove FIFO or match exact? 
                # Simple FIFO for now
                self.open_positions.popleft()
                
            buy_price = event.price - self.step
            if buy_price >= self.lower_price:
                 intent = OrderIntent(
                    strategy_id=self.strategy_id,
                    symbol=self.symbol,
                    side=OrderSide.BUY,
                    quantity=self.amount_per_grid / buy_price,
                    price=buy_price,
                    order_type=OrderType.LIMIT,
                    role=TradeRole.ENTRY
                )
                 self.pending_intents.append(intent)
                 
            # Removed internal PnL calculation. Wallet is source of truth.
