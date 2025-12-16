# Order Book Imbalance Momentum Strategy

## Team Members

- **Tianyi Zhao**
- **Meredith Huang**
- **Gustaf Soederlind**
- **Ashok Meghwall**

---

## Strategy Overview

This strategy predicts short-term price momentum based on order book bid-ask imbalance. When the order book shows significant buying or selling pressure imbalance, the strategy anticipates price movement toward the direction of greater pressure.

## Strategy Type
- **Category**: High-Frequency Momentum
- **Holding Period**: Seconds to minutes
- **Trading Frequency**: High-frequency (multiple times per minute)

## Mathematical Model

### 1. Order Book Imbalance Calculation

For the top N levels of the order book (default N=5), calculate volume-weighted imbalance:

$$
\text{Imbalance} = \frac{\sum_{i=1}^{N} (\text{BidSize}_i - \text{AskSize}_i)}{\sum_{i=1}^{N} (\text{BidSize}_i + \text{AskSize}_i)}
$$

Where:
- $\text{BidSize}_i$: Bid size at level i
- $\text{AskSize}_i$: Ask size at level i
- Imbalance ∈ [-1, 1]: Positive values indicate stronger buying pressure, negative values indicate stronger selling pressure

### 2. Momentum Signal Calculation

Maintain a rolling window of imbalance values (default 20 ticks) and calculate standardized signal:

$$
\text{Signal} = \frac{\text{Imbalance} - \mu}{\sigma}
$$

Where:
- $\mu$: Mean imbalance over the rolling window
- $\sigma$: Standard deviation of imbalance over the rolling window

### 3. Entry Conditions

Enter position when all following conditions are met:

1. **Signal Strength**: $|\text{Signal}| > \text{threshold}$ (default threshold=1.5)
2. **Signal Persistence**: Signal maintains same direction for M consecutive ticks (default M=3)
3. **Volatility Filter**: $\sigma_{\text{price}} > \text{min\_volatility}$ (avoid low volatility environments)
4. **Risk Checks**: Pass position limits and daily loss checks

**Trading Direction**:
- Signal > threshold → Long (expect price increase)
- Signal < -threshold → Short (expect price decrease)

### 4. Exit Conditions

Close position when any of the following conditions is met:

1. **Take Profit**: Profit reaches `target_ticks` × tick_size
2. **Stop Loss**: Loss reaches `max_loss_ticks` × tick_size  
3. **Signal Reversal**: Signal direction reverses and exceeds threshold
4. **Time Exit**: Position held longer than `max_hold_seconds`

### 5. Position Sizing

Dynamic position calculation based on account risk:

$$
\text{PositionSize} = \min\left(\frac{\text{AccountRisk} \times \text{Cash}}{\text{MaxLoss} \times \text{TickSize}}, \text{MaxPosition}\right)
$$

## Directory Structure

```
OrderBookImbalanceStrategy/
├── Strategy/                          # C++ strategy implementation
│   ├── OrderBookImbalanceMomentum.h   # Strategy header file
│   ├── OrderBookImbalanceMomentum.cpp # Strategy implementation
│   ├── Makefile                       # Build configuration
│   └── run_strategy.sh                # Run script
│
├── Analysis/                          # Python analysis tools
│   ├── backtest_engine.py            # Standalone Python backtest engine
│   ├── run_analysis.py               # Results analysis script
│   └── Results/                       # Backtest output directory
│
├── utils/                             # Utility functions
│   ├── data_loader.py                # Data loading utilities
│   ├── performance_metrics.py        # Performance metrics
│   └── visualization.py              # Visualization tools
│
├── config/                            # Configuration files
│   └── strategy_params.yaml          # Strategy parameters
│
├── data/                              # Data directory
│   ├── raw/                          # Raw market data
│   └── processed/                    # Processed data
│
├── requirements.txt                   # Python dependencies
└── README.md                          # This file
```

## Quick Start

### 1. Compile Strategy (C++)

```bash
cd Strategy/
make clean
make
```

### 2. Run Backtest

```bash
./run_strategy.sh
```

### 3. Analyze Results

```bash
cd ../Analysis/
python run_analysis.py
```

## Strategy Parameters

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `book_depth` | int | 5 | Order book depth (number of levels) |
| `imbalance_window` | int | 20 | Rolling window size for imbalance |
| `signal_threshold` | double | 1.5 | Signal trigger threshold (std devs) |
| `confirmation_ticks` | int | 3 | Required consecutive ticks for confirmation |
| `target_ticks` | double | 2.0 | Take profit target (in ticks) |
| `max_loss_ticks` | double | 3.0 | Stop loss limit (in ticks) |
| `max_hold_seconds` | int | 30 | Maximum holding time (seconds) |
| `min_volatility` | double | 0.0001 | Minimum volatility threshold |
| `max_position` | int | 100 | Maximum position size |
| `account_risk_per_trade` | double | 0.002 | Risk per trade (0.2% of account) |

## Risk Management

### Pre-Trade Checks
1. ✅ Market data validity (bid/ask valid)
2. ✅ Position within limits
3. ✅ Daily loss within threshold
4. ✅ Spread reasonability (avoid market anomalies)
5. ✅ Volatility meets minimum requirement

### Position Monitoring
1. 🔴 Real-time stop loss monitoring (every tick)
2. 🔴 Time-based risk control (forced exit)
3. 🔴 Emergency flatten mechanism (account-level risk)

## Performance Baseline

Preliminary backtest results on historical data:

| Metric | Value |
|--------|-------|
| Backtest Period | TBD |
| Total Trades | TBD |
| Win Rate | TBD |
| Sharpe Ratio | TBD |
| Max Drawdown | TBD |
| Daily Avg PnL | TBD |

*Note: Actual performance depends on market conditions and parameter tuning*

## Known Limitations

1. **Data Dependency**: Requires high-quality order book depth data (Level 2)
2. **Latency Sensitive**: Strategy is sensitive to execution latency; production requires low-latency infrastructure
3. **Market Microstructure**: Performance may vary significantly across different markets
4. **Transaction Costs**: High-frequency trading requires careful consideration of cumulative fees and slippage

## Future Enhancements

- [ ] Multi-level imbalance weighting (weight different price levels)
- [ ] Machine learning signal enhancement (order book feature extraction)
- [ ] Adaptive thresholds (dynamic adjustment based on market regime)
- [ ] Multi-instrument coordination (cross-instrument order flow analysis)
- [ ] Cost optimization (smart order routing)

## Technical Requirements

- C++17 or higher
- Strategy Studio Framework
- Python 3.8+
- Dependencies: see `requirements.txt`

## Attribution

Based on original project architecture  
Template source: UIUC FIN556 Final Project

## License

This project is for educational and research purposes only

