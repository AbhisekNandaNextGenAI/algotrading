# Development Plan: Production Readiness Roadmap

This document outlines the **code changes** and **feature implementations** required to upgrade the NexusTrader Bot from a prototype to a production-grade trading system.

## 1. Objective
Transform the current polling-based Python script into a low-latency, resilient, and observable trading system capable of running 24/7 with real capital.

## 2. Phase 1: Core Engine Upgrades (Latency Reduction)
**Goal**: Reduce reaction time from ~5000ms (REST polling) to ~50ms (WebSocket).

### A. Implement WebSocket Manager
- **File**: `utils/websocket_client.py` (New File)
- **Library**: Use `ccxt.pro` (if license available) or `aiohttp`/`websockets` for raw Blofin API.
- **Features**:
  - `subscribe_ticker(symbol)`: Push updates for price.
  - `subscribe_orders(symbol)`: Push updates for order fills.
  - `Auto-Reconnect`: Exponential backoff logic for connection drops.
  - `Heartbeat`: Send ping/pong frames to keep connection alive.

### B. Event-Driven Strategy Adapter
- **Modify**: `strategies/base.py`
- **Change**: Add `on_ticker_update(price)` and `on_order_update(order)` abstract methods.
- **Impact**: Strategies no longer `sleep()`; they react instantly to incoming data.

## 3. Phase 2: Risk Management Engine (Safety Filters)
**Goal**: Protect capital from bugs, crashes, or extreme market events.

### A. Pre-Trade Filters (The "Gatekeeper")
- **File**: `utils/risk_manager.py` (New File)
- **Logic**:
  - `check_order_size(amount, price)`: Reject if value > $1,000 (configurable max).
  - `check_daily_drawdown()`: If daily loss > 5%, block new orders.
  - `check_price_deviation(limit_price, market_price)`: Reject if limit price is > 5% away from market (prevents fat-finger).

### B. Integration
- **Modify**: `utils/client.py` -> `place_order()`
- **Logic**: Wrap the API call with risk checks.
  ```python
  if not risk_manager.can_trade():
      raise RiskException("Trade rejected by Risk Manager")
  ```

## 4. Phase 3: Production Telemetry ("Backtracking")
**Goal**: Record *exactly* what the bot saw and did for debugging and verification.

### A. Data Logger Module
- **File**: `utils/data_logger.py` (New File)
- **Database**: SQLite (local file: `data/trade_log.db`)
- **Schema**:
  - `market_tick`: (timestamp, symbol, bid, ask)
  - `strategy_signal`: (timestamp, strategy_name, signal_type, signal_value)
  - `order_event`: (timestamp, order_id, status, filled_amount, avg_price)

### B. Implementation specifics
- **Async Logging**: Use a separate thread or async queue to write to DB so trading is not blocked by disk I/O.
- **Rotation**: Auto-archive logs older than 7 days to save space.

## 5. Phase 4: Production Configuration
**Goal**: Secure and flexible environment management.

### A. Enhanced Config
- **Modify**: `config.py`
- **Additions**:
  - `WS_URL`: WebSocket endpoint.
  - `RISK_MAX_ORDER_SIZE`: Configurable limit.
  - `RISK_MAX_DRAWDOWN`: Configurable percentage.
  - `LOG_LEVEL`: Switch between DEBUG/INFO/WARNING.

## 6. Implementation Timeline

| Phase | Task | Est. Effort |
|-------|------|-------------|
| 1 | WebSocket Manager | 2 Days |
| 2 | Risk Manager & Filters | 1 Day |
| 3 | Data Logger (SQLite) | 1 Day |
| 4 | Integration Testing | 1 Day |
| **Total** | | **5 Days** |

## 7. Immediate Next Steps for Developer
1. Create `utils/risk_manager.py` stub.
2. Prototype WebSocket connection in `tests/test_ws.py`.
3. Sets up SQLite table schema in `utils/data_logger.py`.
