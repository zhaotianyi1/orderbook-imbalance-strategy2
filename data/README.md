# Data Directory

This directory contains market data for backtesting.

## Structure

```
data/
├── raw/            # Raw market data files
├── processed/      # Preprocessed data
└── README.md       # This file
```

## Required Data Format

### Order Book Data

```csv
timestamp,bid,ask,bid_size_1,bid_size_2,...,ask_size_1,ask_size_2,...
2021-11-05 09:30:00,100.00,100.02,50,45,...,48,42,...
```

**Required Columns:**
- `timestamp`: Date and time
- `bid`: Best bid price
- `ask`: Best ask price
- `bid_size_1` through `bid_size_N`: Bid sizes by level
- `ask_size_1` through `ask_size_N`: Ask sizes by level

**Optional:**
- `tick_size`: Minimum price increment (default: 0.01)

## Generate Synthetic Data

```python
from utils.data_loader import generate_synthetic_orderbook_data

df = generate_synthetic_orderbook_data(n_ticks=1000, seed=42)
df.to_csv('data/raw/synthetic_data.csv', index=False)
```

## Data Sources

- Strategy Studio exports
- Market data providers (Polygon.io, Alpaca, IB)
- Synthetic data generator

## Quality Checks

✅ No missing timestamps  
✅ Bid < Ask  
✅ Positive sizes  
✅ Reasonable price ranges  

## Storage

- **Tick Data**: ~1 GB/day/instrument
- **Format**: CSV, Parquet, or HDF5
- **Backup**: Keep raw data backups

## Privacy

⚠️ Do not commit proprietary data. Add to `.gitignore`:

```
data/raw/*.csv
data/processed/*.csv
```

