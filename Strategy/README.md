# OrderBookImbalanceMomentum Strategy - C++ Implementation

## Overview

This directory contains the C++ implementation of the Order Book Imbalance Momentum strategy.

## Files

- **OrderBookImbalanceMomentum.h**: Strategy header file (392 lines)
- **OrderBookImbalanceMomentum.cpp**: Strategy implementation (673 lines)
- **Makefile**: Build configuration
- **run_strategy.sh**: Build and run script

## Build Instructions

### Prerequisites

- C++17 compatible compiler (g++ 7.0+)
- Strategy Studio framework
- Boost libraries (date_time, system)

### Configuration

Update `Makefile` with your Strategy Studio path:

```makefile
SS_DIR = /path/to/your/strategy_studio
```

### Compile

```bash
make clean
make
```

This generates `OrderBookImbalanceMomentum.so`.

## Strategy Architecture

### Event Handlers

- **OnTrade()**: Processes market trades, updates state machine
- **OnTopQuote()**: Calculates order book imbalance
- **OnOrderUpdate()**: Handles order fills and cancellations

### State Machine

```
IDLE → IN_POSITION → EXITING → IDLE
  ↓                      ↑
COOLDOWN ←──────────────┘
```

### Key Components

1. **Signal Generation**
   - `CalculateOrderBookImbalance()`: Compute bid/ask imbalance
   - `UpdateAndCalculateSignal()`: Z-score calculation
   - `GenerateSignal()`: Trading signal (+1/-1/0)
   - `IsSignalConfirmed()`: Confirmation mechanism

2. **Risk Management**
   - `IsSafeToTrade()`: Pre-trade checks
   - `CalculateVolatility()`: Market volatility
   - `CalculatePositionSize()`: Risk-based sizing
   - `ShouldEmergencyFlatten()`: Emergency conditions

3. **Trading Logic**
   - `ProcessEntry()`: Entry execution
   - `CheckAndProcessExit()`: Exit monitoring
   - `ShouldExit()`: Exit conditions

4. **Order Management**
   - `SendMarketOrder()`: Market orders
   - `SendLimitOrder()`: Limit orders
   - `CancelAllOrders()`: Batch cancellation
   - `EmergencyFlatten()`: Force liquidation

## Parameters

All parameters defined in `DefineStrategyParams()`:

- `book_depth`: 5
- `imbalance_window`: 20
- `signal_threshold`: 1.5
- `confirmation_ticks`: 3
- `target_ticks`: 2.0
- `max_loss_ticks`: 3.0
- `max_hold_seconds`: 30
- `max_position`: 100
- `account_risk_per_trade`: 0.002
- `debug`: true

## Signal Logic

### Imbalance Calculation

```cpp
imbalance = (total_bid_size - total_ask_size) / (total_bid_size + total_ask_size)
```

### Z-Score Signal

```cpp
z_score = (current_imbalance - mean) / std_dev
signal = (z_score > threshold) ? 1 : (z_score < -threshold) ? -1 : 0
```

## Risk Management

### Pre-Trade Checks

✅ Market data validity  
✅ Spread limits  
✅ Position limits  
✅ Daily loss limits  
✅ Consecutive loss limits  

### In-Position Monitoring

🔴 Real-time stop loss  
🔴 Time-based exit  
🔴 Signal reversal  

## Debugging

Enable debug mode for detailed logs:

```cpp
debug_ = true;
```

Logs include:
- Signal calculations
- Order submissions
- Entry/exit triggers
- Risk violations

## Troubleshooting

### Compilation Errors

- Check Strategy Studio paths in Makefile
- Verify C++17 support: `g++ --version`
- Ensure Boost libraries installed

### No Trades

- Check debug logs
- Verify signals being generated
- Reduce `signal_threshold`
- Check volatility filter

## Performance

- **Latency**: Sub-millisecond per tick
- **Memory**: O(N) where N = window size
- **CPU**: Optimized for real-time processing

## License

Educational and research use only.

