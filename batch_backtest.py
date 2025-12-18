from utils.backtest import BacktestEngine
import sys

def main():
    symbols = ['BTC-USDT', 'ETH-USDT', 'BNB-USDT', 'LTC-USDT']
    days = 1825 # 5 Years
    timeframe = '15m'
    strategy = 'grid'
    
    print(f"🚀 Starting Batch Backtest for {len(symbols)} symbols")
    print(f"📅 Period: {days} days | Timeframe: {timeframe} | Strategy: {strategy} | Mode: DYNAMIC")
    print("=" * 60)
    
    for symbol in symbols:
        print(f"\nProcessing {symbol}...")
        try:
            engine = BacktestEngine(
                symbol=symbol,
                timeframe=timeframe,
                initial_balance=10000,
                days=days,
                use_real_data=True
            )
            
            # Load data first to ensure it's available
            print(f"Fetching data for {symbol}...")
            engine.load_data(force_synthetic=False)
            
            # Run grid strategy backtest
            print(f"Running backtest for {symbol}...")
            result = engine.backtest_grid(is_dynamic=True, max_exposure_pct=0.4)
            result.print_summary()
            
        except Exception as e:
            print(f"❌ Error Backtesting {symbol}: {e}")
    
    print("\n✅ Batch Backtest Complete")

if __name__ == "__main__":
    main()
