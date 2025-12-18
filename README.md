# NexusTrader Bot (Blofin Edition) 🤖

Automated trading bot for Blofin exchange implementing three core strategies: **Infinity Grid**, **Funding Arbitrage**, and **Trend Following**.

![Python](https://img.shields.io/badge/Python-3.11+-blue?logo=python)
![License](https://img.shields.io/badge/License-MIT-green)
![Platform](https://img.shields.io/badge/Exchange-Blofin-orange)

---

## 📋 Table of Contents

- [Features](#features)
- [Strategies](#strategies)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [Backtesting](#backtesting)
- [Project Structure](#project-structure)
- [Configuration](#configuration)

---

## ✨ Features

| Feature | Description |
|---------|-------------|
| **3 Trading Strategies** | Grid, Trend Following, Funding Arbitrage |
| **Simulation Mode** | Test without risking real money |
| **Comprehensive Backtesting** | Test strategies on historical data |
| **Real Data Fetching** | Live OHLCV data from Blofin API |
| **Performance Metrics** | Sharpe, Sortino, Calmar ratios + more |
| **Visualization** | Equity curves, comparison charts, HTML reports |

---

## 📈 Strategies

### 1. Infinity Grid Trading
Profit from sideways markets by placing buy/sell orders at fixed intervals.
- Best for: Ranging/sideways markets
- Risk level: Medium
- [📖 Read Full Explanation](docs/GRID_STRATEGY.md)

### 2. Trend Following (EMA Crossover)
Ride market trends using 9/21 EMA crossover signals.
- Best for: Trending markets
- Risk level: Medium-High
- [📖 Read Full Explanation](docs/TREND_STRATEGY.md)

### 3. Funding Rate Arbitrage
Collect funding payments via delta-neutral positions (Spot + Perp hedge).
- Best for: High funding rate environments
- Risk level: Low
- [📖 Read Full Explanation](docs/ARBITRAGE_STRATEGY.md)

---

## 🚀 Installation

### 1. Clone & Setup Environment
```bash
git clone https://github.com/your-repo/crypto-blofin-bot.git
cd crypto-blofin-bot

# Create virtual environment
python -m venv env
source env/bin/activate  # On Windows: env\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Configure API Credentials
Create a `.env` file in the project root:
```env
BLOFIN_API_KEY=your_api_key
BLOFIN_API_SECRET=your_api_secret
BLOFIN_PASSPHRASE=your_passphrase
```

> ⚠️ **Note**: Without credentials, the bot runs in simulation/read-only mode.

---

## ⚡ Quick Start

### Run in Simulation Mode (Safe - No Real Orders)
```bash
# Grid Trading
python main.py run --strategy grid --symbol BTC-USDT --simulation

# Trend Following
python main.py run --strategy trend --symbol BTC-USDT --simulation

# Funding Arbitrage
python main.py run --strategy arb --symbol BTC-USDT --simulation
```

### Run Live Trading (Requires API Keys)
```bash
python main.py run --strategy grid --symbol BTC-USDT
```

---

## 📊 Backtesting

Test strategies against historical data before risking real money.

### Basic Usage
```bash
# Backtest all strategies
python main.py backtest --balance 10000 --timeframe 5m --days 30

# Backtest specific strategy
python main.py backtest --strategy trend --balance 10000 --days 60
```

### Command Options
| Option | Description | Default |
|--------|-------------|---------|
| `--strategy` | Strategy to test: `grid`, `trend`, `arb`, `all` | `all` |
| `--balance` | Initial balance in USD | `10000` |
| `--timeframe` | Candle timeframe: `1m`, `5m`, `15m`, `30m`, `1h`, `4h` | `5m` |
| `--days` | Number of days to backtest | `30` |
| `--symbol` | Trading pair | `BTC-USDT` |

### Sample Output
```
================================================================================
  STRATEGY COMPARISON
================================================================================
Strategy            Final Balance    Return  Win Rate   Sharpe   Max DD
--------------------------------------------------------------------------------
Trend Following    $     9,835.28    -1.65%     23.1%    -9.63    2.58%
Grid Trading       $     9,977.66    -0.22%    100.0%   -14.01    0.39%
Funding Arbitrage  $    10,636.16    +6.36%      0.0%   175.94    0.00%
================================================================================

🏆 Best Performer: Funding Arbitrage ($10,636.16)
```

### Generated Reports
After backtesting, find visualizations in `reports/`:
- `trend_following_equity.png` - Equity curve chart
- `grid_trading_equity.png` - Equity curve chart
- `strategy_comparison.png` - Side-by-side comparison
- `backtest_report_YYYYMMDD.html` - Full HTML report

---

## 📁 Project Structure

```
Crypto-Blofin-R-D/
├── main.py                 # CLI entry point
├── config.py               # Configuration management
├── requirements.txt        # Python dependencies
├── .env                    # API credentials (not committed)
│
├── strategies/             # Trading strategy implementations
│   ├── base.py            # Base strategy class
│   ├── grid.py            # Infinity Grid strategy
│   ├── trend.py           # Trend Following (EMA)
│   └── arbitrage.py       # Funding Rate Arbitrage
│
├── utils/                  # Utility modules
│   ├── client.py          # Blofin API wrapper (CCXT)
│   ├── backtest.py        # Backtesting engine
│   ├── data_loader.py     # Historical data fetching
│   └── visualizer.py      # Charts & reports
│
├── docs/                   # Strategy documentation
│   ├── GRID_STRATEGY.md
│   ├── TREND_STRATEGY.md
│   └── ARBITRAGE_STRATEGY.md
│
├── data/cache/             # Cached historical data
├── reports/                # Generated backtest reports
└── tests/                  # Unit tests
```

---

## ⚙️ Configuration

Key settings in `config.py`:

| Setting | Description | Default |
|---------|-------------|---------|
| `GRID_LEVELS` | Number of grid levels | `10` |
| `GRID_BS_AMT` | Amount per grid trade (BTC) | `0.001` |
| `TREND_TIMEFRAME` | EMA calculation timeframe | `4h` |

---

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# Run with coverage
pytest tests/ --cov=strategies --cov=utils
```

---

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

---

## ⚠️ Disclaimer

This software is for educational purposes only. Trading cryptocurrencies carries significant risk. Always:
- Test thoroughly in simulation mode first
- Never trade with money you can't afford to lose
- Understand the strategies before using them live
