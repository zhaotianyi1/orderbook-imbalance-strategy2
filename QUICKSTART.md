# Quick Start Guide

## Prerequisites

- C++17 compiler
- Python 3.8+
- Strategy Studio (optional, for C++ backtesting)

## Three Steps to Get Started

### 1. Install Python Dependencies

```bash
pip install -r requirements.txt
```

### 2. Compile C++ Strategy (Optional)

```bash
cd Strategy
make
```

### 3. Run Python Backtest

```bash
cd Analysis
python backtest_engine.py
```

## Configure Parameters

Edit `config/strategy_params.yaml` to adjust strategy parameters.

Key parameters:
- `signal_threshold`: 1.5 (signal threshold)
- `confirmation_ticks`: 3 (confirmation ticks required)
- `target_ticks`: 2.0 (take profit)
- `max_loss_ticks`: 3.0 (stop loss)

## Analyze Results

```bash
cd Analysis
python run_analysis.py
```

## Directory Structure

```
OrderBookImbalanceStrategy/
├── Strategy/           # C++ implementation
├── Analysis/           # Python analysis tools
├── utils/              # Utility modules
├── config/             # Configuration files
└── data/               # Market data
```

## Next Steps

1. Review complete documentation: `README.md`
2. Adjust parameters: `config/strategy_params.yaml`
3. Run backtest and analyze results

## Getting Help

For issues, please refer to:
- README.md - Complete documentation
- Strategy/README.md - C++ implementation details
- data/README.md - Data format requirements

---

**Happy Trading!** 🚀
