# Deployment Plan: Blofin Trading Bot

This document outlines the step-by-step process to deploy the NexusTrader Bot (Blofin Edition) to a production server.

## 1. Server Requirements

### Hardware / Cloud Provider
- **Provider**: AWS (recommended), DigitalOcean, or Vultr.
- **Instance Type**: 
  - AWS: `t3.micro` or `t3.small` (sufficient for Python bot).
  - RAM: Minimum 1GB (2GB recommended).
  - Storage: 20GB SSD.
- **Region**: Choose a region close to Blofin's servers (usually Tokyo or Singapore for Asian exchanges, but check Blofin docs) to minimize latency.

### Operating System
- **OS**: Ubuntu 22.04 LTS (Stable, secure, widely supported).

## 2. Environment Setup

### System Dependencies
```bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3.11 python3.11-venv python3-pip git screen -y
```

### Application Setup
1. **Clone Repository**:
   ```bash
   git clone <your-repo-url>
   cd Crypto-Blofin-R-D
   ```
2. **Virtual Environment**:
   ```bash
   python3.11 -m venv env
   source env/bin/activate
   pip install -r requirements.txt
   ```

## 3. Blofin API Integration & Security

### API Key Management
> **CRITICAL**: Never commit `.env` files to Git.

1. **Create API Keys**:
   - Log in to Blofin.
   - Create new API keys.
   - Permissions: **Read**, **Trade**. (DISABLE Withdrawal).
   - Bind IP Address: set to your VPS Static IP for extra security.

2. **Production Configuration**:
   Create `.env` on the server:
   ```bash
   nano .env
   ```
   Add:
   ```env
   BLOFIN_API_KEY=your_production_key
   BLOFIN_API_SECRET=your_production_secret
   BLOFIN_PASSPHRASE=your_passphrase
   MODE=PRODUCTION
   ```

## 4. Process Management (Systemd)

Use `systemd` to keep the bot running 24/7 and auto-restart on failure.

1. **Create Service File**: `/etc/systemd/system/nexus-bot.service`
   ```ini
   [Unit]
   Description=NexusTrader Bot
   After=network.target

   [Service]
   Type=simple
   User=ubuntu
   WorkingDirectory=/home/ubuntu/Crypto-Blofin-R-D
   ExecStart=/home/ubuntu/Crypto-Blofin-R-D/env/bin/python main.py run --strategy grid --symbol BTC-USDT
   Restart=always
   RestartSec=5
   EnvironmentFile=/home/ubuntu/Crypto-Blofin-R-D/.env

   [Install]
   WantedBy=multi-user.target
   ```

2. **Enable & Start**:
   ```bash
   sudo systemctl daemon-reload
   sudo systemctl enable nexus-bot
   sudo systemctl start nexus-bot
   ```

3. **Monitor Logs**:
   ```bash
   journalctl -u nexus-bot -f
   ```

## 5. WebSocket & "Backtracking" (Data Logging)

### Current Architecture (REST Polling)
The current bot uses **REST polling** (checking prices every 5 seconds). This is robust but slower.

### Production WebSocket Upgrade (Recommended)
 To reduce latency to milliseconds, we should upgrade to WebSocket streams.
- **Action**: Implement `ccxt.pro` or Blofin's WS API to listen for `trade` and `orderbook` updates pushed by the server.
- **Benefit**: Instant reaction to price moves.

### "Backtracking" (Data Recording)
To ensure strategy validity, we must record the *exact* data the bot sees in production.
- **Implementation**: Add a `DataLogger` module.
- **Storage**: SQLite (lightweight) or TimeScaleDB.
- **What to Log**: 
  - Timestamp
  - Bid/Ask Price
  - Funding Rate
  - Bot's Internal State (Calculated Indicators)
- **Purpose**: Compare live execution vs backtest theory. If the bot loses money, you replay this "Backtrack" data to debug why.

## 6. Safety Filters (Risk Management)

Before going live, implement these critical safety guards:

### A. Kill Switch (Max Drawdown Limit)
**Logic**: If equity drops by > 5% in 24h, **CLOSE ALL POSITIONS** and **STOP**.
- *Implementation Needed*: Add `check_drawdown()` in the main loop.

### B. Order Size Limits
**Logic**: Hard cap on order size to prevent "fat finger" errors.
- *Limit*: Max order value = $1,000 (or 10% of balance).

### C. Price Band Protection
**Logic**: Do not trade if price moves > 10% in 5 mins (Flash crash protection).

### D. API Rate Limit Handling
**Logic**: Use exponential backoff if API errors occur to avoid IP ban.

## 7. Rollout Checklist

- [ ] VPS secured (SSH keys only, firewall enabled).
- [ ] API Keys restricted to IP & Trade-only.
- [ ] Bot running in `systemd` with auto-restart.
- [ ] Safety Filters (Drawdown limit) active.
- [ ] "Backtracking" Logger recording data.
- [ ] Notification system (Discord/Telegram) connected for alerts.

## 8. Managing Multiple Algorithms (Multi-Bot Setup)

To run multiple strategies simultaneously (e.g., Grid on BTC, Trend on ETH), use **Systemd Template Units**.

### A. Create Environment Files for Each Bot
Instead of a single `.env`, create one configuration per bot instance:

**File**: `.env.btc-grid`
```env
# Shared Credentials
BLOFIN_API_KEY=...
BLOFIN_API_SECRET=...
BLOFIN_PASSPHRASE=...

# Instance Specifics
SYMBOL=BTC-USDT
STRATEGY=grid
```

**File**: `.env.eth-trend`
```env
# ... (Same credentials)
SYMBOL=ETH-USDT
STRATEGY=trend
```

### B. Create Template Service File
**File**: `/etc/systemd/system/nexus-bot@.service`
*Note the `@` symbol.*

```ini
[Unit]
Description=NexusTrader Bot - Instance %i
After=network.target

[Service]
Type=simple
User=ubuntu
WorkingDirectory=/home/ubuntu/Crypto-Blofin-R-D
# Load the specific env file based on the instance name (%i)
EnvironmentFile=/home/ubuntu/Crypto-Blofin-R-D/.env.%i
# Use the variables from the env file in the command
ExecStart=/home/ubuntu/Crypto-Blofin-R-D/env/bin/python main.py run --strategy ${STRATEGY} --symbol ${SYMBOL}
Restart=always

[Install]
WantedBy=multi-user.target
```

### C. Manage Instances
Reload daemon to pick up the new template:
```bash
sudo systemctl daemon-reload
```

**Start specific bots:**
```bash
# Start BTC Grid Bot (uses .env.btc-grid)
sudo systemctl start nexus-bot@btc-grid

# Start ETH Trend Bot (uses .env.eth-trend)
sudo systemctl start nexus-bot@eth-trend
```

**Enable auto-start on boot:**
```bash
sudo systemctl enable nexus-bot@btc-grid
sudo systemctl enable nexus-bot@eth-trend
```

**Monitor logs for a specific bot:**
```bash
journalctl -u nexus-bot@btc-grid -f
```
