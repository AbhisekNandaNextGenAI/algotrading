from dataclasses import dataclass
from enum import Enum
from typing import Optional, Dict, Any
import time

class TradeRole(Enum):
    ENTRY = "entry"
    EXIT = "exit"
    HEDGE = "hedge"
    NEUTRAL = "neutral"

class OrderSide(Enum):
    BUY = "buy"
    SELL = "sell"

class OrderType(Enum):
    LIMIT = "limit"
    MARKET = "market"

@dataclass
class MarketEvent:
    exchange: str
    symbol: str
    data: Dict[str, Any]  # {bid, ask, last, etc.}
    timestamp: float = 0.0

    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()

@dataclass
class OrderIntent:
    strategy_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: Optional[float]  # None for market orders
    order_type: OrderType
    role: TradeRole = TradeRole.NEUTRAL
    timestamp: float = 0.0
    
    def __post_init__(self):
        if self.timestamp == 0.0:
            self.timestamp = time.time()

@dataclass
class FillEvent:
    strategy_id: str  # derived from order tracking
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    fee: float
    order_id: str
    role: TradeRole
    timestamp: float = 0.0

@dataclass
class StrategyMetric:
    strategy_id: str
    metrics: Dict[str, Any]
    timestamp: float = 0.0
