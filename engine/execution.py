import time
from datetime import datetime
import uuid
import random
from typing import List, Dict, Optional
from engine.types import OrderIntent, OrderType, OrderSide, FillEvent, MarketEvent
from engine.wallet import WalletEngine
from engine.market_data import MarketDataEngine

class ExecutionEngine:
    def __init__(self, wallet: WalletEngine, market_data: MarketDataEngine, client=None):
        self.wallet = wallet
        self.market_data = market_data
        self.client = client  # BlofinClient
        self.orders: Dict[str, Dict] = {} # Internal order tracking
        self.simulation = True
        
    def process_intents(self, intents: List[OrderIntent]) -> List[FillEvent]:
        fills = []
        for intent in intents:
            fill = self._execute_intent(intent)
            if fill:
                fills.append(fill)
        return fills
            
    def _execute_intent(self, intent: OrderIntent):
        # 1. Get current market price
        current_price = self.market_data.get_price(intent.symbol)
        if current_price == 0 and intent.price:
             current_price = intent.price # Fallback if no market data yet
        
        # 2. Risk Check
        if not self.wallet.check_risk(intent, current_price):
            print(f"Order rejected by Risk Engine: {intent}")
            return

        # 3. Execution (Simulated or Live)
        order_id = str(uuid.uuid4())
        
        if self.simulation:
            # Check for fillability
            is_marketable = False
            if intent.order_type == OrderType.MARKET:
                is_marketable = True
            elif intent.order_type == OrderType.LIMIT:
                if intent.side == OrderSide.BUY and intent.price >= current_price:
                    is_marketable = True
                elif intent.side == OrderSide.SELL and intent.price <= current_price:
                    is_marketable = True
            
            if is_marketable:
                
                # Apply simulated slippage
                slippage_pct = random.uniform(0.0001, 0.0005) # 0.01% - 0.05%
                slippage = current_price * slippage_pct
                
                fill_price = current_price
                if intent.side == OrderSide.BUY:
                    fill_price += slippage
                else:
                    fill_price -= slippage
                
                # Fee (Taker usually 0.06% on blofin, let's use 0.001 as previously or 0.0006)
                fee = fill_price * intent.quantity * 0.0006 
                
                print(f"EXEC [SIM]: FILLED {intent.side.value} {intent.quantity} @ {fill_price:.2f} (Slip: {slippage:.4f})")
                
                # Log Order to DB
                try:
                    from models.db import SessionLocal, Order
                    db = SessionLocal()
                    order = Order(
                        id=order_id,
                        strategy_id=intent.strategy_id,
                        symbol=intent.symbol,
                        side=intent.side.value,
                        limit_price=intent.price,
                        status="FILLED",
                        created_at=datetime.utcnow()
                    )
                    db.add(order)
                    db.commit()
                    db.close()
                except Exception as e:
                    print(f"DB Order Log Error: {e}")

                return FillEvent(
                    strategy_id=intent.strategy_id,
                    symbol=intent.symbol,
                    side=intent.side,
                    quantity=intent.quantity,
                    price=fill_price,
                    fee=fee,
                    order_id=order_id,
                    role=intent.role,
                    timestamp=time.time()
                )
            else:
                # Queue it
                print(f"EXEC [SIM]: QUEUED {intent.side.value} {intent.quantity} @ {intent.price}")
                self.orders[order_id] = {
                    "intent": intent,
                    "id": order_id,
                    "status": "open"
                }

                # Log Order to DB
                try:
                    from models.db import SessionLocal, Order
                    db = SessionLocal()
                    order = Order(
                        id=order_id,
                        strategy_id=intent.strategy_id,
                        symbol=intent.symbol,
                        side=intent.side.value,
                        limit_price=intent.price,
                        status="OPEN",
                        created_at=datetime.utcnow()
                    )
                    db.add(order)
                    db.commit()
                    db.close()
                except Exception as e:
                    print(f"DB Order Log Error: {e}")

                return None
        
        else:
            # Real API Call
            if self.client:
                try:
                    # Map to Blofin API
                    # resp = self.client.place_order(...)
                    # Record order_id mappings
                    pass
                except Exception as e:
                    print(f"Execution Error: {e}")

    def check_orders(self, event: MarketEvent) -> List[FillEvent]:
        """Check pending orders against new market price"""
        if not self.simulation:
            return []
            
        fills = []
        current_price = float(event.data.get('last', 0))
        if current_price == 0:
            return []

        for order_id, order in list(self.orders.items()):
            intent = order['intent']
            if intent.symbol != event.symbol:
                continue
                
            is_fillable = False
            if intent.side == OrderSide.BUY and current_price <= intent.price:
                is_fillable = True
            elif intent.side == OrderSide.SELL and current_price >= intent.price:
                is_fillable = True
                
            if is_fillable:
                # Apply simulated slippage
                slippage_pct = random.uniform(0.0001, 0.0005)
                slippage = current_price * slippage_pct
                
                fill_price = intent.price # Limit order fills at limit or better? 
                # Actually in SIM, if price crossed, we fill at limit price usually, OR current market price?
                # If we had a Buy Limit @ 100, and price gaps to 90. We get filled at 100 (if someone matches) or 90?
                # Matching engine usually fills at best available. If we are taker, we pay market. 
                # If we are maker (resting), we get filled at our price.
                # Let's assume Maker fill at Limit Price.
                
                # Wait, if we are simulating slippage on a RESTING order, it means we might get filled slightly worse? 
                # No, Maker orders don't have negative slippage usually. They earn fees (or pay less).
                # But for simplicity/conservatism as requested "realistic":
                # Let's use the Limit Price as the base fill price.
                fill_price = intent.price
                
                # Fee
                fee = fill_price * intent.quantity * 0.0006

                print(f"EXEC [SIM]: TRIGGERED {intent.side.value} @ {fill_price} (Maker)")

                # Log Update to DB
                try:
                    from models.db import SessionLocal, Order, Fill
                    db = SessionLocal()
                    
                    # Update Order Status
                    order_record = db.query(Order).filter(Order.id == order_id).first()
                    if order_record:
                        order_record.status = "FILLED"
                    
                    # Create Fill
                    fill = Fill(
                        id=str(uuid.uuid4()),
                        order_id=order_id,
                        price=fill_price,
                        qty=intent.quantity,
                        fee=fee,
                        slippage=0.0, # Maker usually 0 slippage vs their limit
                        timestamp=datetime.utcnow()
                    )
                    db.add(fill)
                    db.commit()
                    db.close()
                except Exception as e:
                    print(f"DB Trigger Log Error: {e}")

                fills.append(FillEvent(
                    strategy_id=intent.strategy_id,
                    symbol=intent.symbol,
                    side=intent.side,
                    quantity=intent.quantity,
                    price=fill_price, 
                    fee=fee,
                    order_id=order_id,
                    role=intent.role,
                    timestamp=time.time()
                ))
                del self.orders[order_id]
                
        return fills
            

