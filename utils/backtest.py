"""
Comprehensive Backtesting Engine for all trading strategies.
Supports: Trend Following, Grid Trading, and Funding Arbitrage strategies.
Includes advanced performance metrics and visualization.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from dataclasses import dataclass
from typing import List, Dict, Tuple, Optional
import random

# Local imports
from utils.data_loader import DataLoader
from utils.visualizer import BacktestVisualizer


@dataclass
class Trade:
    """Represents a single trade"""
    timestamp: datetime
    side: str  # 'buy' or 'sell'
    price: float
    quantity: float
    pnl: float = 0.0
    trade_type: str = ''  # 'entry', 'exit', 'grid_buy', 'grid_sell', etc.


class BacktestResult:
    """Holds backtest results for a strategy with advanced metrics"""
    def __init__(self, strategy_name: str, initial_balance: float):
        self.strategy_name = strategy_name
        self.initial_balance = initial_balance
        self.final_balance = initial_balance
        self.trades: List[Trade] = []
        self.equity_curve: List[Tuple[datetime, float]] = []
        self.max_drawdown = 0.0
        self.win_rate = 0.0
        self.total_trades = 0
        self.winning_trades = 0
        self.losing_trades = 0
        self.profit_factor = 0.0
        # Advanced metrics
        self.sharpe_ratio = 0.0
        self.sortino_ratio = 0.0
        self.calmar_ratio = 0.0
        self.avg_trade_pnl = 0.0
        self.largest_win = 0.0
        self.largest_loss = 0.0
        self.funding_collected = 0.0  # For arbitrage
        self.grid_status = ""      # For grid strategy details
        
    def calculate_metrics(self):
        """Calculate all performance metrics including Sharpe, Sortino, Calmar"""
        if not self.trades:
            return
            
        self.total_trades = len([t for t in self.trades if t.side == 'sell'])
        profits = [t.pnl for t in self.trades if t.pnl > 0]
        losses = [t.pnl for t in self.trades if t.pnl < 0]
        all_pnls = [t.pnl for t in self.trades if t.pnl != 0]
        
        self.winning_trades = len(profits)
        self.losing_trades = len(losses)
        
        if self.total_trades > 0:
            self.win_rate = self.winning_trades / self.total_trades * 100
            
        total_profit = sum(profits) if profits else 0
        total_loss = abs(sum(losses)) if losses else 1
        self.profit_factor = total_profit / total_loss if total_loss > 0 else total_profit
        
        # Trade statistics
        if all_pnls:
            self.avg_trade_pnl = np.mean(all_pnls)
            self.largest_win = max(profits) if profits else 0
            self.largest_loss = min(losses) if losses else 0
        
        # Calculate max drawdown and returns from equity curve
        if self.equity_curve:
            equities = [e[1] for e in self.equity_curve]
            peak = self.initial_balance
            max_dd = 0
            
            for equity in equities:
                if equity > peak:
                    peak = equity
                dd = (peak - equity) / peak * 100
                if dd > max_dd:
                    max_dd = dd
            self.max_drawdown = max_dd
            
            # Calculate returns for ratio calculations
            if len(equities) > 1:
                returns = np.diff(equities) / np.array(equities[:-1])
                
                # Sharpe Ratio (annualized, assuming 5-min candles)
                # ~105,120 5-min candles per year
                periods_per_year = 105120
                if len(returns) > 0 and np.std(returns) > 0:
                    self.sharpe_ratio = np.mean(returns) / np.std(returns) * np.sqrt(periods_per_year)
                
                # Sortino Ratio (only downside deviation)
                downside_returns = returns[returns < 0]
                if len(downside_returns) > 0 and np.std(downside_returns) > 0:
                    self.sortino_ratio = np.mean(returns) / np.std(downside_returns) * np.sqrt(periods_per_year)
                
                # Calmar Ratio (return / max drawdown)
                total_return = (self.final_balance - self.initial_balance) / self.initial_balance * 100
                if self.max_drawdown > 0:
                    self.calmar_ratio = total_return / self.max_drawdown
    
    def print_summary(self):
        """Print detailed summary with advanced metrics"""
        self.calculate_metrics()
        returns = ((self.final_balance - self.initial_balance) / self.initial_balance) * 100
        
        print("\n" + "=" * 60)
        print(f"  {self.strategy_name.upper()} STRATEGY BACKTEST RESULTS")
        print("=" * 60)
        print(f"  Initial Balance:    ${self.initial_balance:,.2f}")
        print(f"  Final Balance:      ${self.final_balance:,.2f}")
        print(f"  Net P&L:            ${self.final_balance - self.initial_balance:,.2f}")
        print(f"  Return:             {returns:+.2f}%")
        print("-" * 60)
        print(f"  Total Trades:       {self.total_trades}")
        print(f"  Winning Trades:     {self.winning_trades}")
        print(f"  Losing Trades:      {self.losing_trades}")
        print(f"  Win Rate:           {self.win_rate:.1f}%")
        print(f"  Profit Factor:      {self.profit_factor:.2f}")
        print(f"  Max Drawdown:       {self.max_drawdown:.2f}%")
        print("-" * 60)
        print(f"  Sharpe Ratio:       {self.sharpe_ratio:.2f}")
        print(f"  Sortino Ratio:      {self.sortino_ratio:.2f}")
        print(f"  Calmar Ratio:       {self.calmar_ratio:.2f}")
        print(f"  Avg Trade P&L:      ${self.avg_trade_pnl:,.2f}")
        if self.funding_collected > 0:
            print(f"  Funding Collected:  ${self.funding_collected:,.2f}")
        if self.grid_status:
            print(f"  Grid Status:        {self.grid_status}")
        print("=" * 60)


class BacktestEngine:
    """
    Comprehensive backtesting engine supporting multiple strategies.
    Features:
    - Real data fetching from Blofin API with caching
    - Synthetic data generation fallback
    - Advanced performance metrics (Sharpe, Sortino, Calmar)
    - Visualization and HTML report generation
    """
    
    def __init__(self, symbol: str = 'BTC-USDT', timeframe: str = '5m', 
                 initial_balance: float = 10000, days: int = 30,
                 use_real_data: bool = True):
        self.symbol = symbol
        self.timeframe = timeframe
        self.initial_balance = initial_balance
        self.days = days
        self.use_real_data = use_real_data
        self.data = None
        self.funding_rates = None
        self.data_loader = DataLoader(symbol, timeframe)
        self.visualizer = BacktestVisualizer()
        
    def load_data(self, force_synthetic: bool = False) -> pd.DataFrame:
        """
        Load historical price data.
        Tries to fetch real data from Blofin API, falls back to synthetic.
        
        Args:
            force_synthetic: If True, skip API and use synthetic data
        """
        if self.use_real_data and not force_synthetic:
            self.data = self.data_loader.load(
                days=self.days, 
                use_cache=True,
                force_synthetic=False
            )
        else:
            self.data = self.data_loader.generate_synthetic(
                days=self.days,
                start_price=90000
            )
        
        return self.data
    
    def generate_funding_rates(self) -> pd.DataFrame:
        """Generate synthetic funding rate data for arbitrage backtesting"""
        if self.data is None:
            self.load_data()
            
        # Funding rates typically every 8 hours
        funding_times = pd.date_range(
            start=self.data['timestamp'].iloc[0],
            end=self.data['timestamp'].iloc[-1],
            freq='8h'
        )
        
        # Generate funding rates with some persistence (mean-reverting)
        np.random.seed(43)
        rates = []
        rate = 0.0001  # Start at 0.01%
        
        for _ in range(len(funding_times)):
            # Mean-reverting process
            rate = rate * 0.8 + np.random.normal(0.0001, 0.0003)
            rate = max(-0.001, min(0.001, rate))  # Clamp to realistic range
            rates.append(rate)
        
        self.funding_rates = pd.DataFrame({
            'timestamp': funding_times,
            'funding_rate': rates
        })
        
        return self.funding_rates

    # =========================================================================
    # TREND FOLLOWING STRATEGY BACKTEST
    # =========================================================================
    
    def backtest_trend(self, ema_fast: int = 9, ema_slow: int = 21, 
                       position_size_pct: float = 0.95) -> BacktestResult:
        """
        Backtest EMA crossover trend following strategy.
        
        Args:
            ema_fast: Fast EMA period
            ema_slow: Slow EMA period
            position_size_pct: Percentage of balance to use per trade
        """
        if self.data is None:
            self.load_data()
            
        result = BacktestResult("Trend Following", self.initial_balance)
        df = self.data.copy()
        
        # Calculate EMAs
        df['EMA_fast'] = df['close'].ewm(span=ema_fast, adjust=False).mean()
        df['EMA_slow'] = df['close'].ewm(span=ema_slow, adjust=False).mean()
        
        balance = self.initial_balance
        position = 0.0
        entry_price = 0.0
        
        print(f"\n🔄 Running Trend Following backtest (EMA {ema_fast}/{ema_slow})...")
        
        for i in range(ema_slow + 1, len(df)):
            row = df.iloc[i]
            prev = df.iloc[i - 1]
            
            # Golden Cross - BUY signal
            if prev['EMA_fast'] <= prev['EMA_slow'] and row['EMA_fast'] > row['EMA_slow']:
                if position == 0:
                    # Buy with position_size_pct of balance
                    buy_amount = balance * position_size_pct
                    position = buy_amount / row['close']
                    entry_price = row['close']
                    balance -= buy_amount
                    
                    result.trades.append(Trade(
                        timestamp=row['timestamp'],
                        side='buy',
                        price=row['close'],
                        quantity=position,
                        trade_type='entry'
                    ))
            
            # Death Cross - SELL signal
            elif prev['EMA_fast'] >= prev['EMA_slow'] and row['EMA_fast'] < row['EMA_slow']:
                if position > 0:
                    # Sell entire position
                    sell_value = position * row['close']
                    pnl = sell_value - (position * entry_price)
                    balance += sell_value
                    
                    result.trades.append(Trade(
                        timestamp=row['timestamp'],
                        side='sell',
                        price=row['close'],
                        quantity=position,
                        pnl=pnl,
                        trade_type='exit'
                    ))
                    position = 0
            
            # Track equity curve
            equity = balance + (position * row['close'])
            result.equity_curve.append((row['timestamp'], equity))
        
        # Close any open position at end
        if position > 0:
            final_price = df.iloc[-1]['close']
            balance += position * final_price
        
        result.final_balance = balance
        return result

    # =========================================================================
    # GRID TRADING STRATEGY BACKTEST
    # =========================================================================
    
    def calculate_indicators(self, df: pd.DataFrame) -> pd.DataFrame:
        """Calculate ATR and ADX indicators for the dataframe"""
        high = df['high']
        low = df['low']
        close = df['close']
        
        # ATR
        tr1 = high - low
        tr2 = (high - close.shift()).abs()
        tr3 = (low - close.shift()).abs()
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
        df['ATR'] = tr.rolling(window=14).mean()
        
        # ADX
        plus_dm = high.diff()
        minus_dm = low.diff()
        plus_dm[plus_dm < 0] = 0
        minus_dm[minus_dm > 0] = 0
        
        tr14 = tr.rolling(window=14).sum()
        plus_di = 100 * (plus_dm.ewm(alpha=1/14).mean() / df['ATR'])
        minus_di = 100 * (minus_dm.abs().ewm(alpha=1/14).mean() / df['ATR'])
        dx = (abs(plus_di - minus_di) / (plus_di + minus_di)) * 100
        df['ADX'] = dx.rolling(window=14).mean()
        
        return df.fillna(0)

    # =========================================================================
    # GRID TRADING STRATEGY BACKTEST
    # =========================================================================
    
    def backtest_grid(self, grid_levels: int = 10, grid_range_pct: float = 0.10,
                      amount_per_grid: float = None, is_dynamic: bool = True,
                      max_exposure_pct: float = 0.4, atr_period: int = 14,
                      adx_period: int = 14, adx_threshold: int = 25) -> BacktestResult:
        """
        Backtest grid trading strategy using the 'Corrected Dynamic Grid' logic.
        
        Args:
            grid_levels: Number of grid levels (one side)
            grid_range_pct: (Unused in ATR mode)
            amount_per_grid: USD amount per grid order
            is_dynamic: Unused flag (kept for signature compatibility, strictly using provided dynamic logic)
            max_exposure_pct: Max % of balance to hold in inventory
            atr_period: Period for ATR
            adx_period: Period for ADX
            adx_threshold: ADX threshold to pause trading
        """
        if self.data is None:
            self.load_data()
        
        from collections import deque
        import numpy as np

        # Result container
        result = BacktestResult("Corrected Dynamic Grid", self.initial_balance)
        
        df = self.data.copy()
        balance = self.initial_balance
        
        # --- Indicators (User provided implementation) ---
        df['TR'] = np.maximum(
            df['high'] - df['low'],
            np.maximum(
                (df['high'] - df['close'].shift()).abs(),
                (df['low'] - df['close'].shift()).abs()
            )
        )
        df['ATR'] = df['TR'].rolling(atr_period).mean()

        # --- ADX ---
        up = df['high'] - df['high'].shift()
        down = df['low'].shift() - df['low']
        
        # Use numpy where for speed and safety
        plus_dm = np.where((up > down) & (up > 0), up, 0.0)
        minus_dm = np.where((down > up) & (down > 0), down, 0.0)
        
        # Handle first row NaN if necessary
        plus_dm = pd.Series(plus_dm, index=df.index)
        minus_dm = pd.Series(minus_dm, index=df.index)

        tr14 = df['TR'].rolling(adx_period).sum()
        plus_di = 100 * (plus_dm.rolling(adx_period).sum() / tr14)
        minus_di = 100 * (minus_dm.rolling(adx_period).sum() / tr14)
        
        # Avoid division by zero
        sum_di = plus_di + minus_di
        dx = 100 * (plus_di - minus_di).abs() / sum_di
        df['ADX'] = dx.rolling(adx_period).mean()
        df['PDI'] = plus_di
        df['MDI'] = minus_di

        # --- Grid State ---
        open_positions = deque()   # each: {'price': float, 'qty': float}
        grid_prices = []
        # lower = upper = None # user had these but unused in main loop except setup
        grid_active = False
        
        # Stats
        pauses = 0
        
        # Hedge State
        hedge_qty = 0.0
        hedge_entry_price = 0.0
        
        # Fee/Slippage Config for Step Calculation
        fee_rate = 0.001 # 0.1%
        min_profit_mult = 6.0 # Need 6x fees to be safe (0.6% min)
        
        def calculate_step(price, atr):
            # User Goal: "High ATR -> tighter grid, more trades" -> FAILED (Churn)
            # New Goal: "Wider Step, Real Swings"
            # Previous: step = atr * 0.5
            # New: step = atr * 1.2
            raw_step = atr * 1.2
            
            # Fee Floor: Price * Fee * Safety
            min_step = price * fee_rate * min_profit_mult
            
            return max(raw_step, min_step)

        def setup_grid(price, step):
            # Recalculate levels around current price using dynamic step
            non_local_grid_prices = [price + i * step for i in range(-grid_levels, grid_levels + 1) if i != 0]
            return non_local_grid_prices

        print(f"\n📈 Running Delta-Neutral Smart Grid (Scaled Hedge 0.7 + Wide Step)...")
        
        # Iteration
        start_idx = max(atr_period, adx_period) + 1
        
        for i in range(start_idx, len(df)):
            row = df.iloc[i]
            price = row['close']
            atr = row['ATR']
            adx = row['ADX']
            pdi = row['PDI'] 
            mdi = row['MDI']

            if pd.isna(atr) or pd.isna(adx):
                continue
            
            # --- 1. Determine Scaled Hedge Ratio (Continuous) ---
            # Range: ADX < 20 -> 0.0
            #        ADX 20-50 -> Scale 0.0 to 0.7
            #        ADX > 50 -> 0.7 (Max Cap)
            
            hedge_cap = 0.7
            adx_low = 20
            adx_high = 50
            
            if adx <= adx_low:
                hedge_ratio = 0.0
            elif adx >= adx_high:
                hedge_ratio = hedge_cap
            else:
                pct = (adx - adx_low) / (adx_high - adx_low)
                hedge_ratio = pct * hedge_cap

            # --- 2. Calculate Target Hedge ---
            items_qty = sum(p['qty'] for p in open_positions)
            target_hedge_qty = items_qty * hedge_ratio
            
            # --- 3. Rebalance Hedge ---
            # Tolerance to avoid tiny dust trades
            if abs(target_hedge_qty - hedge_qty) > (items_qty * 0.02): # 2% tolerance to reduce churn
                if target_hedge_qty > hedge_qty:
                    # ADD to Hedge
                    add_qty = target_hedge_qty - hedge_qty
                    if hedge_qty > 0:
                        total_cost = (hedge_qty * hedge_entry_price) + (add_qty * price)
                        hedge_qty += add_qty
                        hedge_entry_price = total_cost / hedge_qty
                    else:
                        hedge_qty = add_qty
                        hedge_entry_price = price
                    result.trades.append(Trade(timestamp=row['timestamp'], side='sell', price=price, quantity=add_qty, trade_type='hedge_increase'))

                elif target_hedge_qty < hedge_qty:
                    # REDUCE Hedge
                    reduce_qty = hedge_qty - target_hedge_qty
                    pnl = (hedge_entry_price - price) * reduce_qty
                    balance += pnl
                    hedge_qty -= reduce_qty
                    if hedge_qty < 1e-9: 
                        hedge_qty = 0.0
                        hedge_entry_price = 0.0
                    result.trades.append(Trade(timestamp=row['timestamp'], side='buy', price=price, quantity=reduce_qty, pnl=pnl, trade_type='hedge_decrease'))

            # --- 4. Grid Operations (Continuous + Aggressive) ---
            
            # Dynamic Step Calculation
            current_step = calculate_step(price, atr)

            # Initialize grid if needed (or re-center? user logic doesn't re-center often)
            # Simplification: We use current_step for targets, but grid_prices are fixed around a center?
            # Dynamic Grid typically re-centers or adds levels. 
            # With `setup_grid` called once, grid_active is always True after start.
            # So grid_prices NEVER update?
            # This effectively makes it a "Static Grid" that never moves.
            # This is why it stops trading if price ranges out!
            # FIX: We need mobile grid prices (Trailing Grid / Infinite Grid).
            
            # I will modify the logic to be "Infinite Grid":
            # 1. Maintain a 'reference price' (last grid center).
            # 2. If price moves > step, buy/sell and shift grid?
            # OR simpler:
            # Buy if price < Lowest_Position_Price - Step.
            # Buy if No Position and price < MA?
            # The current static `grid_prices` is the bottleneck for long term trading!
            
            # Revised Logic:
            # - If no positions: center grid here.
            # - If positions: 
            #   - Buy Limit = Min(Pos Price) - Step
            #   - Sell Limit = Max(Pos Price) + Step (or per position target)
            
            # Let's fix the grid generation to be dynamic 'Infinite' style for this run.
            
            # Optimization: Generate levels on the fly relative to current price
            # This ensures we always have levels to buy/sell.
            # "Grid trades only in ranges" -> Buy if price drops 1 step.
            
            # NOTE: For backtest fidelity to "Aggressive Grid", we assume infinite levels exist.
            # We trigger a buy if `price <= last_buy_price - step`.
            # We trigger a sell if `price >= pos_entry + step`.
            
            # Existing Loop Logic Check:
            # It uses `grid_prices` generated ONCE?
            # `if not grid_active: grid_prices = setup_grid...`
            # With "Continuous" execution, grid_active is always True after start.
            # So grid_prices NEVER update?
            # This effectively makes it a "Static Grid" that never moves.
            # This is why it stops trading if price ranges out!
            # FIX: We need mobile grid prices (Trailing Grid / Infinite Grid).
            
            # I will modify the logic to be "Infinite Grid":
            # 1. Maintain a 'reference price' (last grid center).
            # 2. If price moves > step, buy/sell and shift grid?
            # OR simpler:
            # Buy if price < Lowest_Position_Price - Step.
            # Buy if No Position and price < MA?
            # The current static `grid_prices` is the bottleneck for long term trading!
            
            # Revised Logic:
            # - If no positions: center grid here.
            # - If positions: 
            #   - Buy Limit = Min(Pos Price) - Step
            #   - Sell Limit = Max(Pos Price) + Step (or per position target)
            
            # Let's fix the grid generation to be dynamic 'Infinite' style for this run.
            
            if not open_positions:
                # No inventory -> Center grid here
                # Create a set of levels around current Price
                grid_prices = setup_grid(price, current_step)
            else:
                # We have inventory. 
                # Ensure we have buy levels below the lowest position
                min_pos_price = min(p['price'] for p in open_positions)
                if price < min_pos_price: 
                     # We are dropping below inventory.
                     # The static grid_prices might not cover this deeply if range is small.
                     # But `setup_grid` creates +/- grid_levels * step.
                     # If price drifts far, we run out of levels.
                     pass 
            
            # Update grid prices to follow price drift roughly if we want "Infinite"?
            # User constraint: "Grid trades only in ranges".
            # But "Aggressive".
            # Let's Refresh grid levels if price moves significantly outside?
            # Or simply: always have buy levels below current price.
            
            # To fix "Profit Factor 1.0" and "Zero Returns" -> Likely running out of range.
            # I will re-center the grid if price is outside the bounds of current logic?
            # Re-center Logic (Lazy)
            # Only shift if price is truly outside the core range to avoid recalculation churn
            # And prevent 'micro-shifts' that realign grid lines for no reason
            
            non_local_grid_prices = grid_prices # Use current unless updated
            
            # If empty or far out
            min_grid = min(grid_prices) if grid_prices else price
            max_grid = max(grid_prices) if grid_prices else price
            
            # Use a buffer of 2 steps before shifting
            buffer = current_step * 2
            if not grid_prices or price < (min_grid - buffer) or price > (max_grid + buffer):
                 grid_prices = setup_grid(price, current_step)

            # Exposure check
            inventory_value = sum(p['qty'] * price for p in open_positions)
            max_exposure = (balance + inventory_value) * max_exposure_pct
            
            # Grid logic
            order_value = self.initial_balance * 0.01 
            
            # BUY LOGIC
            for gp in grid_prices:
                is_held = any(abs(p['price'] - gp) < (gp*0.0001) for p in open_positions)
                
                if price <= gp and not is_held and inventory_value < max_exposure:
                     if balance >= order_value:
                        qty = order_value / gp
                        balance -= order_value
                        open_positions.append({'price': gp, 'qty': qty})
                        inventory_value += order_value
                        result.trades.append(Trade(timestamp=row['timestamp'], side='buy', price=gp, quantity=qty, trade_type='grid_buy'))

            # SELL LOGIC (FIFO)
            if open_positions:
                oldest = open_positions[0]
                target_price = oldest['price'] + current_step # Use dynamic aggressive step
                
                if price >= target_price:
                    pos = open_positions.popleft()
                    qty = pos['qty']
                    sell_price = price 
                    pnl = (sell_price - pos['price']) * qty
                    balance += (sell_price * qty)
                    inventory_value -= (pos['price'] * qty) 
                    result.trades.append(Trade(timestamp=row['timestamp'], side='sell', price=sell_price, quantity=qty, pnl=pnl, trade_type='grid_sell'))
            
            # Update Equity
            curr_inv_val = sum(p['qty'] * price for p in open_positions)
            curr_hedge_pnl = (hedge_entry_price - price) * hedge_qty if hedge_qty > 0 else 0.0
            
            total_equity = balance + curr_inv_val + curr_hedge_pnl
            result.equity_curve.append((row['timestamp'], total_equity))
            
        # Final Liquidation
        final_price = df.iloc[-1]['close']
        
        # Close Hedge
        if hedge_qty > 0:
            pnl = (hedge_entry_price - final_price) * hedge_qty
            balance += pnl
            result.trades.append(Trade(timestamp=df.iloc[-1]['timestamp'], side='buy', price=final_price, quantity=hedge_qty, pnl=pnl, trade_type='hedge_close_final'))
            
        # Close Inventory
        for p in open_positions:
            pnl = (final_price - p['price']) * p['qty']
            balance += final_price * p['qty']
            result.trades.append(Trade(
                timestamp=df.iloc[-1]['timestamp'],
                side='sell', price=final_price, quantity=p['qty'], pnl=pnl, trade_type='liquidation'
            ))
            
        result.final_balance = balance
        result.grid_status = f"✅ Scaled Hedge (0.7) | Aggressive Grid"
        return result

    # =========================================================================
    # FUNDING ARBITRAGE STRATEGY BACKTEST
    # =========================================================================
    
    def backtest_arbitrage(self, entry_threshold: float = 0.0003, 
                           exit_threshold: float = 0.0,
                           position_size_pct: float = 0.90) -> BacktestResult:
        """
        Backtest funding rate arbitrage strategy.
        
        Strategy:
        - When funding rate is high (positive), short perp + long spot
        - Collect funding payments every 8 hours
        - Exit when funding rate drops below threshold
        
        Args:
            entry_threshold: Funding rate to enter (e.g., 0.0003 = 0.03%)
            exit_threshold: Funding rate to exit position
            position_size_pct: Percentage of balance to use
        """
        if self.data is None:
            self.load_data()
        if self.funding_rates is None:
            self.generate_funding_rates()
            
        result = BacktestResult("Funding Arbitrage", self.initial_balance)
        df = self.data.copy()
        
        balance = self.initial_balance
        position_size_usd = 0.0
        position_qty = 0.0
        entry_price = 0.0
        in_position = False
        funding_collected = 0.0
        
        print(f"\n💰 Running Funding Arbitrage backtest...")
        print(f"   Entry threshold: {entry_threshold*100:.3f}%")
        print(f"   Exit threshold: {exit_threshold*100:.3f}%")
        
        # Merge funding rates with price data
        df['funding_rate'] = np.nan
        for _, fr_row in self.funding_rates.iterrows():
            # Find closest timestamp in price data
            idx = df['timestamp'].searchsorted(fr_row['timestamp'])
            if 0 <= idx < len(df):
                df.loc[df.index[idx], 'funding_rate'] = fr_row['funding_rate']
        
        df['funding_rate'] = df['funding_rate'].fillna(method='ffill')
        
        for i, row in df.iterrows():
            current_price = row['close']
            funding_rate = row.get('funding_rate', 0) or 0
            
            # Check for funding payment collection (simplified - every time we see a new rate)
            if in_position and pd.notna(row['funding_rate']):
                # Funding payment = position_size * funding_rate
                # Since we're short perp with positive funding, we receive payment
                if funding_rate > 0:
                    payment = position_size_usd * funding_rate
                    funding_collected += payment
                    balance += payment
            
            # Entry condition
            if not in_position and funding_rate >= entry_threshold:
                position_size_usd = balance * position_size_pct
                position_qty = position_size_usd / current_price
                entry_price = current_price
                in_position = True
                
                # We don't deduct balance because we're delta-neutral
                # (long spot + short perp cancel out)
                
                result.trades.append(Trade(
                    timestamp=row['timestamp'],
                    side='buy',
                    price=current_price,
                    quantity=position_qty,
                    trade_type='arb_entry'
                ))
            
            # Exit condition
            elif in_position and funding_rate < exit_threshold:
                # Close position
                # PnL from position is minimal (delta-neutral), main profit is from funding
                price_pnl = (current_price - entry_price) * position_qty  # Usually ~0 for hedged
                total_pnl = funding_collected + price_pnl
                
                result.trades.append(Trade(
                    timestamp=row['timestamp'],
                    side='sell',
                    price=current_price,
                    quantity=position_qty,
                    pnl=total_pnl,
                    trade_type='arb_exit'
                ))
                
                in_position = False
                position_size_usd = 0
                position_qty = 0
                funding_collected = 0
            
            # Track equity
            result.equity_curve.append((row['timestamp'], balance))
        
        # Close any open position at end
        if in_position:
            final_price = df.iloc[-1]['close']
            price_pnl = (final_price - entry_price) * position_qty
            balance += funding_collected + price_pnl
        
        result.final_balance = balance
        return result

    # =========================================================================
    # RUN ALL STRATEGIES
    # =========================================================================
    
    def run_all(self, generate_report: bool = True) -> Dict[str, BacktestResult]:
        """Run backtest for all strategies and compare results"""
        print("\n" + "=" * 60)
        print("  COMPREHENSIVE STRATEGY BACKTEST")
        print("=" * 60)
        print(f"  Symbol: {self.symbol}")
        print(f"  Timeframe: {self.timeframe}")
        print(f"  Initial Balance: ${self.initial_balance:,.2f}")
        print(f"  Test Period: {self.days} days")
        print("=" * 60)
        
        # Load data once for all strategies
        if self.data is None:
            self.load_data()
        self.generate_funding_rates()
        
        results = {}
        
        # Run each strategy
        results['trend'] = self.backtest_trend()
        results['grid'] = self.backtest_grid()
        results['arbitrage'] = self.backtest_arbitrage()
        
        # Print individual results
        for result in results.values():
            result.print_summary()
        
        # Print comparison
        self._print_comparison(results)
        
        # Generate visualizations and report
        if generate_report:
            self._generate_visualizations(results)
        
        return results
    
    def _generate_visualizations(self, results: Dict[str, BacktestResult]):
        """Generate charts and HTML report"""
        print("\n📊 Generating visualizations...")
        
        # Generate equity curve for each strategy
        for name, result in results.items():
            if result.equity_curve:
                chart_path = self.visualizer.plot_equity_curve(
                    result.equity_curve,
                    result.strategy_name,
                    result.initial_balance
                )
                print(f"  ✓ {result.strategy_name} equity curve: {chart_path}")
        
        # Generate comparison chart
        comparison_path = self.visualizer.plot_comparison(results)
        print(f"  ✓ Strategy comparison: {comparison_path}")
        
        # Generate HTML report
        report_path = self.visualizer.generate_report(results)
        print(f"  ✓ HTML Report: {report_path}")
    
    def _print_comparison(self, results: Dict[str, BacktestResult]):
        """Print strategy comparison table with advanced metrics"""
        print("\n" + "=" * 80)
        print("  STRATEGY COMPARISON")
        print("=" * 80)
        print(f"{'Strategy':<18} {'Final Balance':>14} {'Return':>9} {'Win Rate':>9} {'Sharpe':>8} {'Max DD':>8}")
        print("-" * 80)
        
        for name, result in results.items():
            result.calculate_metrics()
            returns = ((result.final_balance - result.initial_balance) / result.initial_balance) * 100
            print(f"{result.strategy_name:<18} ${result.final_balance:>13,.2f} {returns:>+8.2f}% {result.win_rate:>8.1f}% {result.sharpe_ratio:>8.2f} {result.max_drawdown:>7.2f}%")
        
        print("=" * 80)
        
        # Find best strategy
        best = max(results.values(), key=lambda x: x.final_balance)
        print(f"\n🏆 Best Performer: {best.strategy_name} (${best.final_balance:,.2f})")


# Convenience function for quick backtesting
def run_backtest(symbol='BTC-USDT', timeframe='5m', initial_balance=10000, days=30):
    """Quick backtest runner"""
    engine = BacktestEngine(symbol, timeframe, initial_balance, days)
    return engine.run_all()


if __name__ == "__main__":
    run_backtest()
