"""
Data Loader Utilities

Functions for loading and preprocessing market data for backtesting.

Author: Strategy Studio User
"""

import pandas as pd
import numpy as np
from typing import Optional, Tuple, List
import os


def load_strategy_studio_results(strategy_name: str, date_str: str, 
                                 results_dir: str = "Results") -> Tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Load Strategy Studio backtest results"""
    base_pattern = f"{results_dir}/{strategy_name}_{date_str}"
    
    pnl_df = pd.read_csv(f"{base_pattern}_pnl.csv")
    if 'Time' in pnl_df.columns:
        pnl_df['timestamp'] = pd.to_datetime(pnl_df['Time'])
    
    fills_df = pd.read_csv(f"{base_pattern}_fill.csv")
    if 'TradeTime' in fills_df.columns:
        fills_df['timestamp'] = pd.to_datetime(fills_df['TradeTime'])
    
    orders_df = pd.read_csv(f"{base_pattern}_order.csv")
    if 'EntryTime' in orders_df.columns:
        orders_df['timestamp'] = pd.to_datetime(orders_df['EntryTime'])
    
    return pnl_df, fills_df, orders_df


def load_tick_data(file_path: str, 
                  timestamp_col: str = 'timestamp',
                  parse_dates: bool = True) -> pd.DataFrame:
    """Load tick-level market data"""
    df = pd.read_csv(file_path)
    
    if parse_dates and timestamp_col in df.columns:
        df[timestamp_col] = pd.to_datetime(df[timestamp_col])
        df = df.set_index(timestamp_col)
    
    return df


def generate_synthetic_orderbook_data(n_ticks: int = 1000, 
                                     base_price: float = 100.0,
                                     levels: int = 5,
                                     seed: Optional[int] = None) -> pd.DataFrame:
    """Generate synthetic order book data for testing"""
    if seed is not None:
        np.random.seed(seed)
    
    timestamps = pd.date_range(start='2021-11-05 09:30:00', 
                              periods=n_ticks, 
                              freq='1S')
    
    price_changes = np.random.normal(0, 0.01, n_ticks).cumsum()
    mid_prices = base_price + price_changes
    
    data = {'timestamp': timestamps}
    
    for level in range(1, levels + 1):
        data[f'bid_price_{level}'] = mid_prices - (0.01 * level)
        data[f'bid_size_{level}'] = np.random.uniform(10, 100, n_ticks)
        data[f'ask_price_{level}'] = mid_prices + (0.01 * level)
        data[f'ask_size_{level}'] = np.random.uniform(10, 100, n_ticks)
    
    data['tick_size'] = 0.01
    
    df = pd.DataFrame(data)
    
    return df


def preprocess_market_data(df: pd.DataFrame, 
                          remove_outliers: bool = True,
                          outlier_std: float = 5.0) -> pd.DataFrame:
    """Preprocess market data"""
    df = df.copy()
    
    df = df.drop_duplicates()
    
    if 'timestamp' in df.columns:
        df = df.sort_values('timestamp')
    
    if remove_outliers and 'bid_price_1' in df.columns:
        mid_price = (df['bid_price_1'] + df['ask_price_1']) / 2
        
        mean = mid_price.mean()
        std = mid_price.std()
        
        mask = (mid_price >= mean - outlier_std * std) & \
               (mid_price <= mean + outlier_std * std)
        
        removed = len(df) - mask.sum()
        if removed > 0:
            print(f"Removed {removed} outlier ticks ({removed/len(df)*100:.2f}%)")
        
        df = df[mask]
    
    df = df.fillna(method='ffill').fillna(method='bfill')
    
    return df


def split_train_test(df: pd.DataFrame, 
                    train_ratio: float = 0.7) -> Tuple[pd.DataFrame, pd.DataFrame]:
    """Split data into train and test sets chronologically"""
    split_idx = int(len(df) * train_ratio)
    
    train_df = df.iloc[:split_idx].copy()
    test_df = df.iloc[split_idx:].copy()
    
    print(f"Train: {len(train_df)} rows")
    print(f"Test:  {len(test_df)} rows")
    
    return train_df, test_df


if __name__ == "__main__":
    print("Data Loader Utilities - Example\n")
    
    df = generate_synthetic_orderbook_data(n_ticks=1000, seed=42)
    print(f"Generated {len(df)} ticks")
    print(df.head())
    
    df.to_csv('synthetic_orderbook_data.csv', index=False)
    print("\n✓ Saved to: synthetic_orderbook_data.csv")

