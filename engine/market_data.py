import time
import asyncio
import json
import websockets
from typing import List, Dict, Callable, Any, Set
from engine.types import MarketEvent

class MarketDataEngine:
    def __init__(self):
        self.subscribers: List[Callable[[MarketEvent], None]] = []
        self.latest_data: Dict[str, MarketEvent] = {} # symbol -> event
        self.running = False
        self.ws_url = "wss://openapi.blofin.com/ws/public"
        self.subscribed_symbols: Set[str] = set()
        self.ws_connection = None

    def subscribe(self, callback: Callable[[MarketEvent], None]):
        self.subscribers.append(callback)

    def subscribe_symbol(self, symbol: str):
        if symbol not in self.subscribed_symbols:
            self.subscribed_symbols.add(symbol)
            # If already running, send subscribe message immediately
            if self.running and self.ws_connection:
                asyncio.create_task(self._send_subscription([symbol]))

    def dispatch(self, event: MarketEvent):
        self.latest_data[event.symbol] = event
        for callback in self.subscribers:
            try:
                callback(event)
            except Exception as e:
                print(f"Error in market data subscriber: {e}")

    def get_price(self, symbol: str) -> float:
        if symbol in self.latest_data:
            return float(self.latest_data[symbol].data.get('last', 0.0))
        return 0.0

    async def _send_subscription(self, symbols: List[str]):
        if not self.ws_connection or not symbols:
            return
            
        args = []
        for sym in symbols:
            # Blofin format: channel: tickers, instId: SYM
            args.append({
                "channel": "tickers",
                "instId": sym
            })
            
        msg = {
            "op": "subscribe",
            "args": args
        }
        await self.ws_connection.send(json.dumps(msg))
        print(f"Subscribed to: {symbols}")

    async def _ws_loop(self):
        while self.running:
            try:
                async with websockets.connect(self.ws_url) as ws:
                    self.ws_connection = ws
                    print("Connected to Blofin WebSocket")
                    
                    # Subscribe to all pending symbols
                    if self.subscribed_symbols:
                        await self._send_subscription(list(self.subscribed_symbols))
                        
                    while self.running:
                        try:
                            msg = await asyncio.wait_for(ws.recv(), timeout=20.0)
                            data = json.loads(msg)
                            
                            # Handle Ping? Blofin usually expects "ping" -> "pong" or implicit?
                            # Some exchanges send "ping" string.
                            if data == "ping":
                                await ws.send("pong")
                                continue
                                
                            # Parse Ticker Data
                            if "arg" in data and data["arg"]["channel"] == "tickers":
                                for item in data.get("data", []):
                                    symbol = item["instId"]
                                    event = MarketEvent(
                                        exchange="blofin",
                                        symbol=symbol,
                                        data={
                                            "last": float(item["last"]),
                                            "bid": float(item["bidPrice"]),
                                            "ask": float(item["askPrice"]),
                                            "ts": int(item["ts"])
                                        },
                                        timestamp=time.time()
                                    )
                                    self.dispatch(event)
                                    
                        except asyncio.TimeoutError:
                            # Send Ping to keep alive if needed
                            await ws.send("ping")
                            
            except Exception as e:
                print(f"WebSocket Error: {e}")
                self.ws_connection = None
                await asyncio.sleep(5) # Reconnect delay

    async def start(self):
        self.running = True
        print("Market Data Engine Started (Real-Time)")
        asyncio.create_task(self._ws_loop())
    
    async def stop(self):
        self.running = False
        if self.ws_connection:
            await self.ws_connection.close()
        print("Market Data Engine Stopped")
