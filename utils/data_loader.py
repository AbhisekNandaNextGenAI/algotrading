"""
Data loader utilities for backtesting.
Fetches real historical data from Blofin API or loads from local files.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import ccxt
import os
from pathlib import Path


class DataLoader:
    """
    Historical data loader supporting:
    - Live API fetching from Blofin
    - Local CSV file loading
    - Synthetic data generation (fallback)
    """
    
    # Cache directory for downloaded data
    CACHE_DIR = Path(__file__).parent.parent / "data" / "cache"
    
    def __init__(self, symbol: str = 'BTC-USDT', timeframe: str = '5m'):
        self.symbol = symbol
        self.timeframe = timeframe
        self.exchange = None
        
    def _init_exchange(self):
        """Initialize CCXT exchange (read-only, no credentials needed)"""
        if self.exchange is None:
            # Use Binance for extensive historical data
            self.exchange = ccxt.binance({
                'enableRateLimit': True,
                'options': {'defaultType': 'spot'} 
            })
        return self.exchange
    
    def _get_cache_path(self, days: int) -> Path:
        """Get cache file path for given parameters"""
        self.CACHE_DIR.mkdir(parents=True, exist_ok=True)
        filename = f"{self.symbol.replace('-', '_')}_{self.timeframe}_{days}d.csv"
        return self.CACHE_DIR / filename
    
    def fetch_from_api(self, days: int = 30) -> pd.DataFrame:
        """
        Fetch historical OHLCV data from API.
        
        Args:
            days: Number of days of historical data
            
        Returns:
            DataFrame with OHLCV data
        """
        print(f"📡 Fetching {days} days of {self.timeframe} data from Binance API...")
        
        exchange = self._init_exchange()
        
        # Calculate time range
        end_time = datetime.now()
        start_time = end_time - timedelta(days=days)
        since = int(start_time.timestamp() * 1000)
        print(f"  Debug: Requesting data from {start_time} (timestamp: {since})")
        
        # Timeframe to milliseconds
        tf_map = {
            '1m': 60000, '5m': 300000, '15m': 900000,
            '30m': 1800000, '1h': 3600000, '4h': 14400000
        }
        tf_ms = tf_map.get(self.timeframe, 300000)
        
        all_candles = []
        current_since = since
        
        # Binance uses / separator (e.g. BTC/USDT)
        api_symbol = self.symbol.replace('-', '/')
        
        try:
            while current_since < int(end_time.timestamp() * 1000):
                # Fetch batch of candles (max 1000 per request for Binance)
                candles = exchange.fetch_ohlcv(
                    api_symbol, 
                    self.timeframe, 
                    since=current_since, 
                    limit=1000
                )
                
                print(f"  Debug: Fetched {len(candles)} candles. First: {datetime.fromtimestamp(candles[0][0]/1000) if candles else 'N/A'}")
                
                if not candles:
                    break
                    
                all_candles.extend(candles)
                
                # Move to next batch
                current_since = candles[-1][0] + tf_ms
                
                # Progress indicator
                progress = (current_since - since) / (int(end_time.timestamp() * 1000) - since) * 100
                print(f"  Progress: {min(progress, 100):.0f}%", end='\r')
                
                # Respect rate limits
                if len(candles) < 100:  # Blofin limit might be lower or variable
                    # If we got fewer candles than requested/limit, we're likely at the end
                    if len(candles) == 0:
                        break
                    # Otherwise continue to be safe, but update `since`
                
                # Check if we've reached the end
                if candles[-1][0] >= int(end_time.timestamp() * 1000):
                    break
                    
        except Exception as e:
            print(f"\n⚠️  API error: {e}")
            print("  Falling back to synthetic data...")
            return None
        
        if not all_candles:
            print("  No data received from API")
            return None
            
        # Convert to DataFrame
        df = pd.DataFrame(all_candles, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # Remove duplicates
        df = df.drop_duplicates(subset=['timestamp']).reset_index(drop=True)
        
        print(f"\n✓ Fetched {len(df)} candles from {df['timestamp'].iloc[0]} to {df['timestamp'].iloc[-1]}")
        
        # Cache the data
        cache_path = self._get_cache_path(days)
        df.to_csv(cache_path, index=False)
        print(f"  Cached to {cache_path}")
        
        return df
    
    def load_from_cache(self, days: int = 30) -> pd.DataFrame:
        """Load data from local cache if available"""
        cache_path = self._get_cache_path(days)
        
        if cache_path.exists():
            print(f"📂 Loading cached data from {cache_path}...")
            df = pd.read_csv(cache_path)
            df['timestamp'] = pd.to_datetime(df['timestamp'])
            print(f"✓ Loaded {len(df)} candles from cache")
            return df
        
        return None
    
    def load_from_csv(self, filepath: str) -> pd.DataFrame:
        """Load data from a custom CSV file"""
        print(f"📂 Loading data from {filepath}...")
        df = pd.read_csv(filepath)
        
        # Try to detect timestamp column
        time_cols = ['timestamp', 'time', 'date', 'datetime']
        for col in time_cols:
            if col in df.columns:
                df['timestamp'] = pd.to_datetime(df[col])
                break
        
        # Ensure required columns exist
        required = ['timestamp', 'open', 'high', 'low', 'close']
        missing = [c for c in required if c not in df.columns]
        if missing:
            raise ValueError(f"Missing required columns: {missing}")
        
        print(f"✓ Loaded {len(df)} candles")
        return df
    
    def generate_synthetic(self, days: int = 30, start_price: float = 90000) -> pd.DataFrame:
        """
        Generate synthetic price data for testing.
        Uses geometric brownian motion for realistic price movement.
        """
        print(f"🎲 Generating synthetic {days} days of {self.timeframe} data...")
        
        # Calculate candles
        tf_minutes = {'1m': 1, '5m': 5, '15m': 15, '30m': 30, '1h': 60, '4h': 240}
        minutes = tf_minutes.get(self.timeframe, 5)
        candles_per_day = 24 * 60 // minutes
        total_candles = candles_per_day * days
        
        np.random.seed(42)
        
        # Geometric Brownian Motion parameters
        mu = 0.0002  # Drift (slight positive bias)
        sigma = 0.02 / np.sqrt(candles_per_day)  # Daily volatility normalized
        
        # Generate returns
        returns = np.random.normal(mu, sigma, total_candles)
        prices = start_price * np.exp(np.cumsum(returns))
        
        # Generate timestamps
        timestamps = pd.date_range(
            end=datetime.now(),
            periods=total_candles,
            freq=f'{minutes}min'
        )
        
        # Create OHLC
        df = pd.DataFrame({
            'timestamp': timestamps,
            'close': prices
        })
        
        # Realistic OHLC spread
        volatility = np.abs(np.random.normal(0, 0.002, total_candles))
        df['high'] = df['close'] * (1 + volatility)
        df['low'] = df['close'] * (1 - volatility)
        df['open'] = df['close'].shift(1).fillna(start_price)
        
        # Ensure OHLC consistency
        df['high'] = df[['high', 'close', 'open']].max(axis=1)
        df['low'] = df[['low', 'close', 'open']].min(axis=1)
        df['volume'] = np.random.randint(100, 10000, total_candles)
        
        print(f"✓ Generated {len(df)} synthetic candles")
        print(f"  Price range: ${df['low'].min():,.2f} - ${df['high'].max():,.2f}")
        
        return df
    
    def load(self, days: int = 30, use_cache: bool = True, 
             force_api: bool = False, force_synthetic: bool = False) -> pd.DataFrame:
        """
        Smart data loader. Tries sources in order:
        1. Cache (if use_cache=True)
        2. API (if available)
        3. Synthetic (fallback)
        
        Args:
            days: Number of days of data
            use_cache: Whether to use cached data if available
            force_api: Force API fetch (skip cache)
            force_synthetic: Force synthetic data (skip API)
        """
        # Try cache first
        if use_cache and not force_api and not force_synthetic:
            df = self.load_from_cache(days)
            if df is not None:
                return df
        
        # Try API
        if not force_synthetic:
            df = self.fetch_from_api(days)
            if df is not None:
                return df
        
        # Fall back to synthetic
        return self.generate_synthetic(days)


# Quick test
if __name__ == "__main__":
    loader = DataLoader('BTC-USDT', '5m')
    df = loader.load(days=7)
    print(df.head())
