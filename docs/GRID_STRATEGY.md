# Grid Trading Strategy Explained

> A beginner-friendly guide to understanding how the Grid Trading strategy works.

---

## What is Grid Trading?

Imagine you're at a farmer's market where apple prices go up and down throughout the day. Grid trading is like setting up multiple "buy low, sell high" orders in advance, so you automatically profit from these price swings — without having to watch the market constantly.

---

## How It Works (Simple Explanation)

### Step 1: Set Your Price Range
First, you decide the price range where you think Bitcoin (or any asset) will move. For example:
- **Lowest expected price**: $85,000
- **Highest expected price**: $95,000

### Step 2: Create a "Grid" of Orders
The strategy divides this range into equal steps (like rungs on a ladder):

```
$95,000  ─────  SELL order
$93,000  ─────  SELL order
$91,000  ─────  SELL order
$89,000  ───── ← Current Price ($90,000)
$87,000  ─────  BUY order
$85,000  ─────  BUY order
```

### Step 3: Automatic Trading
- When price **drops** to $87,000 → Your BUY order fills (you bought cheap!)
- When price **rises** back to $89,000 → Your SELL order fills (you sold higher!)
- **Profit**: The $2,000 difference (minus fees)

This happens automatically, over and over, as price bounces within your grid.

---

## Real-World Example

**Your Setup:**
- Starting balance: $10,000
- Grid range: $85,000 - $95,000
- Grid levels: 10 (meaning 10 buy/sell pairs)
- Amount per trade: $500

**What Happens:**

| Time | Price Movement | Action | Result |
|------|---------------|--------|--------|
| 9:00 AM | $90,000 → $88,000 | BUY at $88,000 | Spent $500 |
| 10:30 AM | $88,000 → $90,000 | SELL at $90,000 | Got $511.36 |
| | | **Profit** | **$11.36** |

This repeats every time price crosses a grid line!

---

## When Grid Trading Works Best ✅

| Works Well | Doesn't Work Well |
|------------|-------------------|
| Sideways/ranging markets | Strong trending markets |
| Volatile but bounded price | Price breaks out of range |
| Stable market conditions | Extreme volatility |

---

## Pros and Cons

### ✅ Advantages
- **Passive income**: Works while you sleep
- **Emotion-free**: No need to "time the market"
- **Consistent small profits**: Captures every price swing

### ⚠️ Risks
- **Range breakout**: If price falls below your lowest grid, you're holding at a loss
- **Capital tied up**: Your money is spread across all grid levels
- **Fees add up**: Each trade has fees (typically 0.1%)

---

## Key Terms

| Term | Meaning |
|------|---------|
| **Grid** | The price levels where buy/sell orders are placed |
| **Grid Step** | The price difference between each level |
| **Range** | The total price area covered by your grid |
| **Infinity Grid** | A grid that automatically extends as price moves |

---

## Summary

Grid trading is like setting fish traps at different depths in the ocean. You don't know exactly where the fish will swim, but by covering multiple levels, you're likely to catch some! It's best for markets that move sideways within a predictable range.
