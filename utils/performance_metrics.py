"""
Performance Metrics Calculator

Calculates standard quantitative trading performance metrics
from backtest results.

Author: Strategy Studio User
"""

import pandas as pd
import numpy as np
from typing import Dict, Tuple
import warnings
warnings.filterwarnings('ignore')


def calculate_returns(pnl_series: pd.Series) -> pd.Series:
    """Calculate returns from PnL series"""
    return pnl_series.diff().fillna(0)


def calculate_sharpe_ratio(returns: pd.Series, risk_free_rate: float = 0.04,
                           periods_per_year: int = 252) -> float:
    """Calculate annualized Sharpe ratio"""
    if len(returns) == 0 or returns.std() == 0:
        return 0.0
    
    rf_period = (1 + risk_free_rate) ** (1 / periods_per_year) - 1
    excess_returns = returns - rf_period
    sharpe = np.sqrt(periods_per_year) * (excess_returns.mean() / excess_returns.std())
    
    return sharpe


def calculate_sortino_ratio(returns: pd.Series, risk_free_rate: float = 0.04,
                            periods_per_year: int = 252) -> float:
    """Calculate annualized Sortino ratio (downside deviation)"""
    if len(returns) == 0:
        return 0.0
    
    rf_period = (1 + risk_free_rate) ** (1 / periods_per_year) - 1
    excess_returns = returns - rf_period
    downside_returns = excess_returns[excess_returns < 0]
    
    if len(downside_returns) == 0 or downside_returns.std() == 0:
        return 0.0
    
    sortino = np.sqrt(periods_per_year) * (excess_returns.mean() / downside_returns.std())
    return sortino


def calculate_max_drawdown(pnl_series: pd.Series) -> Tuple[float, float]:
    """Calculate maximum drawdown"""
    if len(pnl_series) == 0:
        return 0.0, 0.0
    
    cummax = pnl_series.cummax()
    drawdown = pnl_series - cummax
    max_dd = drawdown.min()
    max_dd_pct = (max_dd / cummax.max()) * 100 if cummax.max() != 0 else 0
    
    return max_dd, max_dd_pct


def calculate_win_rate(trades_df: pd.DataFrame) -> float:
    """Calculate win rate from trades"""
    if len(trades_df) == 0:
        return 0.0
    
    winning_trades = len(trades_df[trades_df['pnl'] > 0])
    total_trades = len(trades_df)
    
    return winning_trades / total_trades if total_trades > 0 else 0.0


def calculate_profit_factor(trades_df: pd.DataFrame) -> float:
    """Calculate profit factor (gross profit / gross loss)"""
    if len(trades_df) == 0:
        return 0.0
    
    gross_profit = trades_df[trades_df['pnl'] > 0]['pnl'].sum()
    gross_loss = abs(trades_df[trades_df['pnl'] < 0]['pnl'].sum())
    
    if gross_loss == 0:
        return float('inf') if gross_profit > 0 else 0.0
    
    return gross_profit / gross_loss


def calculate_all_metrics(pnl_df: pd.DataFrame, trades_df: pd.DataFrame,
                         risk_free_rate: float = 0.04) -> Dict[str, float]:
    """Calculate all performance metrics"""
    if len(pnl_df) == 0:
        return {}
    
    pnl_series = pnl_df['total_pnl']
    returns = calculate_returns(pnl_series)
    
    total_pnl = pnl_series.iloc[-1] - pnl_series.iloc[0]
    max_dd, max_dd_pct = calculate_max_drawdown(pnl_series)
    
    metrics = {
        'Total PnL': total_pnl,
        'Sharpe Ratio': calculate_sharpe_ratio(returns, risk_free_rate),
        'Sortino Ratio': calculate_sortino_ratio(returns, risk_free_rate),
        'Max Drawdown': max_dd,
        'Max Drawdown %': max_dd_pct,
        'Total Trades': len(trades_df),
        'Win Rate': calculate_win_rate(trades_df) * 100,
        'Profit Factor': calculate_profit_factor(trades_df),
    }
    
    if len(trades_df) > 0:
        winning_trades = trades_df[trades_df['pnl'] > 0]
        losing_trades = trades_df[trades_df['pnl'] < 0]
        
        metrics.update({
            'Avg Win': winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0,
            'Avg Loss': losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0,
            'Avg Trade': trades_df['pnl'].mean(),
        })
    
    return metrics


def print_metrics_table(metrics: Dict[str, float]):
    """Print metrics in a formatted table"""
    print("\n" + "=" * 70)
    print("PERFORMANCE METRICS")
    print("=" * 70)
    
    for name, value in metrics.items():
        if '%' in name:
            formatted_value = f"{value:.2f}%"
        elif 'Ratio' in name:
            formatted_value = f"{value:.4f}"
        elif 'Trades' in name:
            formatted_value = f"{int(value)}"
        else:
            formatted_value = f"${value:,.2f}"
        
        print(f"  {name:30s}: {formatted_value:>15s}")
    
    print("=" * 70 + "\n")

