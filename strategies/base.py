from abc import ABC, abstractmethod
from typing import List, Dict, Any
from engine.types import MarketEvent, OrderIntent, FillEvent

class BaseStrategy(ABC):
    def __init__(self, strategy_id: str, config: Dict[str, Any]):
        self.strategy_id = strategy_id
        self.config = config
        self.active = False
        self.position = 0.0
        self.realized_pnl = 0.0
        self.unrealized_pnl = 0.0

    def start(self):
        self.active = True

    def stop(self):
        self.active = False

    @abstractmethod
    def on_market_event(self, event: MarketEvent):
        """Update internal state based on market data."""
        pass

    @abstractmethod
    def generate_intents(self) -> List[OrderIntent]:
        """Generate trading intents based on current state."""
        pass

    @abstractmethod
    def on_fill(self, event: FillEvent):
        """Handle order fill events to update position and PnL."""
        pass

    def get_metrics(self) -> Dict[str, Any]:
        """Return strategy-specific metrics."""
        return {
            "strategy_id": self.strategy_id,
            "active": self.active,
            "position": self.position,
            "realized_pnl": self.realized_pnl,
            "unrealized_pnl": self.unrealized_pnl
        }
