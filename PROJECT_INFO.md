# Project Information

## Order Book Imbalance Momentum Strategy

A high-frequency momentum trading strategy based on order book imbalance signals.

## Key Features

- **C++ Production Implementation**: Event-driven architecture with Strategy Studio framework (1,065 lines)
- **Python Backtesting Engine**: Standalone backtesting and analysis tools (1,500+ lines)
- **Complete Analysis Suite**: Performance metrics, visualization, and reporting
- **Configurable Parameters**: 14 runtime-adjustable parameters via YAML
- **Risk Management**: Multi-layer risk controls with emergency flatten mechanism

## Project Structure

```
OrderBookImbalanceStrategy/
├── Strategy/               # C++ strategy implementation
├── Analysis/               # Python backtesting and analysis
├── utils/                  # Utility modules
├── config/                 # Configuration files
└── data/                   # Market data directory
```

## Quick Test

```bash
cd Analysis
python backtest_engine.py
python run_analysis.py
```

## Documentation

- `README.md` - Complete strategy documentation
- `QUICKSTART.md` - Quick start guide
- `Strategy/README.md` - C++ implementation details
- `data/README.md` - Data format requirements

## Requirements

- C++17 or higher
- Python 3.8+
- Strategy Studio Framework (optional)
- See `requirements.txt` for Python dependencies

## License

MIT License - See LICENSE file for details

## Attribution

Based on Strategy Studio framework architecture.
Template inspired by UIUC FIN556 Final Project.

---

For complete documentation, see [README.md](README.md)

