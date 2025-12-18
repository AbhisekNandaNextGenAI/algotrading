import pytest
from unittest.mock import MagicMock
from strategies.grid import InfinityGrid
from strategies.arbitrage import FundingArbitrage
from strategies.trend import TrendFollowing

class MockClient:
    def __init__(self):
        self.place_order = MagicMock()
        self.get_ticker = MagicMock(return_value={'last': 50000})
        self.get_funding_rate = MagicMock(return_value={'fundingRate': 0.0002})
        self.round_price = MagicMock(side_effect=lambda s, p: float(p))
        self.round_qty = MagicMock(side_effect=lambda s, q: float(q))
        self.get_candles = MagicMock(return_value=[
            ['1672531200000', '16500', '16600', '16400', '16550', '1000'],
            ['1672534800000', '16550', '16700', '16500', '16650', '1200']
        ])
        self.get_adx = MagicMock(return_value=20.0)

@pytest.fixture
def client():
    return MockClient()

def test_grid_setup(client):
    grid = InfinityGrid(client, "BTC-USDT", 40000, 60000)
    grid.setup()
    # Expect orders to be placed
    assert client.place_order.called
    assert client.place_order.call_count > 0

def test_arb_entry(client):
    arb = FundingArbitrage(client, "BTC-USDT", entry_threshold=0.0001)
    arb.check_funding_rate = MagicMock(return_value=0.0002)
    arb.run()
    
    assert arb.position_open is True
    assert client.place_order.call_count == 2 # Spot buy + Perp sell

def test_trend_logic(client):
    # Mock specific candles for trend
    # Just ensure it runs without error and calls client
    trend = TrendFollowing(client, "BTC-USDT")
    trend.run()
    # It might not trade with default mock data, but shouldn't crash
    assert client.get_candles.called
