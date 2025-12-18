
import ccxt
print("CCXT Version:", ccxt.__version__)
exchange = ccxt.blofin()
print("Has fetchOHLCV:", exchange.has['fetchOHLCV'])
try:
    candles = exchange.fetch_ohlcv('BTC-USDT', '5m', limit=100)
    print(f"Fetched {len(candles)} candles")
    if candles:
        print("First:", candles[0][0], "Last:", candles[-1][0])
except Exception as e:
    print("Error:", e)
