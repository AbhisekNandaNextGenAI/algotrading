from typing import Dict
from engine.types import OrderIntent, OrderSide, FillEvent
import uuid

class WalletEngine:
    def __init__(self, initial_balance: float = 10000.00):
        self.balances: Dict[str, float] = {
            "USDT": initial_balance
        }
        self.positions: Dict[str, Dict[str, Dict[str, float]]] = {
            # strategy_id -> {symbol -> {'qty': float, 'entry_price': float, 'realized_pnl': float}}
        }
        # Global positions are now derived, not stored redundantly

        
        # Risk Limits
        self.max_position_notional = 50000.0
        self.max_drawdown_pct = 0.10  # 10%
        self.initial_equity = initial_balance

    def check_risk(self, intent: OrderIntent, current_price: float) -> bool:
        """
        Check if an order intent violates any risk parameters.
        """
        # 1. Check if we have enough balance (for buys)
        # Simplified: Assuming USDT margined
        cost = intent.quantity * (intent.price or current_price)
        
        if intent.side == OrderSide.BUY:
            # Check notional limits
            current_global_qty = self.get_global_position(intent.symbol)
            current_notional = abs(current_global_qty * current_price)
            if (current_notional + cost) > self.max_position_notional:
                print(f"Risk Reject: Max notional exceeded for {intent.symbol}")
                return False
                
        # 2. Check Strategies max loss (Not implemented in v1 detail)
        
        return True

    def get_global_position(self, symbol: str) -> float:
        total = 0.0
        for strat_pos in self.positions.values():
            if symbol in strat_pos:
                total += strat_pos[symbol]['qty']
        return total

    def on_fill(self, event: FillEvent):
        """Update balances and positions based on fills."""
        # Ensure strategy dict exists
        if event.strategy_id not in self.positions:
            self.positions[event.strategy_id] = {}
        
        # Get current position info
        strat_pos_data = self.positions[event.strategy_id].get(event.symbol, {
            'qty': 0.0, 'entry_price': 0.0, 'realized_pnl': 0.0
        })
        
        current_qty = strat_pos_data['qty']
        avg_entry = strat_pos_data['entry_price']
        cumulative_pnl = strat_pos_data['realized_pnl']
        
        realized_pnl = 0.0
        new_qty = current_qty
        
        if event.side == OrderSide.BUY:
            if current_qty >= 0:
                # Opening/Adding to Long
                total_cost = (current_qty * avg_entry) + (event.quantity * event.price)
                new_qty = current_qty + event.quantity
                if new_qty > 0:
                    avg_entry = total_cost / new_qty
            else:
                # Closing Short
                # PnL = (Entry - Exit) * Qty
                qty_closed = min(event.quantity, abs(current_qty))
                # For short, higher exit price is bad. (Entry - Price) * Qty
                pnl = (avg_entry - event.price) * qty_closed
                realized_pnl += pnl
                
                new_qty = current_qty + event.quantity # e.g. -1 + 0.5 = -0.5
                
                # Check for Flip
                if new_qty > 0:
                    # Excess buy becomes new long
                    # The realized PnL was for the full short amount closed
                    # New entry price is the current fill price
                    avg_entry = event.price
        
        elif event.side == OrderSide.SELL:
            if current_qty <= 0:
                # Opening/Adding to Short
                total_val = (abs(current_qty) * avg_entry) + (event.quantity * event.price)
                new_qty = current_qty - event.quantity
                if abs(new_qty) > 0:
                    avg_entry = total_val / abs(new_qty)
            else:
                # Closing Long
                # PnL = (Exit - Entry) * Qty
                qty_closed = min(event.quantity, abs(current_qty))
                pnl = (event.price - avg_entry) * qty_closed
                realized_pnl += pnl
                
                new_qty = current_qty - event.quantity
                
                # Check for Flip
                if new_qty < 0:
                    # Flipped to Short
                    avg_entry = event.price

        # Update State
        self.positions[event.strategy_id][event.symbol] = {
            'qty': new_qty,
            'entry_price': avg_entry,
            'realized_pnl': cumulative_pnl + realized_pnl
        }
        
        # Update Balance
        self.balances["USDT"] += realized_pnl
        self.balances["USDT"] -= event.fee
        
        # Log to Database (TradeRecord and Fill)
        try:
            from models.db import SessionLocal, TradeRecord, Fill
            db = SessionLocal()
            
            # Legacy TradeRecord (keeping for backward compatibility or view)
            record = TradeRecord(
                id=event.order_id, # Using order_id as trade_id for now, ideally unique fill_id
                strategy_id=event.strategy_id,
                symbol=event.symbol,
                side=event.side.value,
                qty=event.quantity,
                price=event.price,
                pnl=realized_pnl, 
                role=event.role.value
            )
            
            # New Fill Record
            fill = Fill(
                id=str(uuid.uuid4()),
                order_id=event.order_id,
                price=event.price,
                qty=event.quantity,
                fee=event.fee,
                slippage=0.0, # Calculated in Execution, passed in event? FillEvent needs slippage field update?
                # For now assume slippage handled elsewhere or 0 here if not passed
            )
            
            db.add(record)
            db.add(fill)
            db.commit()
            db.close()
        except Exception as e:
            print(f"DB Log Error: {e}")

    def get_balance(self, asset: str = "USDT") -> float:
        return self.balances.get(asset, 0.0)
