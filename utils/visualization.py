"""
Visualization Tools for Strategy Analysis

Provides standard plotting functions for backtest results visualization.

Author: Strategy Studio User
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Optional, Tuple
import warnings
warnings.filterwarnings('ignore')

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


def plot_pnl_and_drawdown(pnl_df: pd.DataFrame, figsize: Tuple[int, int] = (14, 10)):
    """Plot cumulative PnL and drawdown"""
    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=figsize)
    
    ax1.plot(pnl_df['timestamp'], pnl_df['total_pnl'], linewidth=2, label='Cumulative PnL')
    ax1.axhline(y=0, color='r', linestyle='--', alpha=0.3)
    ax1.set_title('Cumulative Profit & Loss', fontsize=14, fontweight='bold')
    ax1.set_xlabel('Time')
    ax1.set_ylabel('PnL ($)')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    cummax = pnl_df['total_pnl'].cummax()
    drawdown = pnl_df['total_pnl'] - cummax
    
    ax2.fill_between(pnl_df['timestamp'], drawdown, 0, 
                     color='red', alpha=0.3, label='Drawdown')
    ax2.plot(pnl_df['timestamp'], drawdown, color='darkred', linewidth=1.5)
    ax2.set_title('Drawdown Over Time', fontsize=14, fontweight='bold')
    ax2.set_xlabel('Time')
    ax2.set_ylabel('Drawdown ($)')
    ax2.legend()
    ax2.grid(True, alpha=0.3)
    
    plt.tight_layout()
    return fig


def plot_position_over_time(pnl_df: pd.DataFrame, figsize: Tuple[int, int] = (14, 6)):
    """Plot position size over time"""
    fig, ax = plt.subplots(figsize=figsize)
    
    colors = ['green' if x > 0 else 'red' if x < 0 else 'gray' 
              for x in pnl_df['position']]
    
    ax.bar(pnl_df['timestamp'], pnl_df['position'], color=colors, alpha=0.6)
    ax.axhline(y=0, color='black', linestyle='-', linewidth=0.8)
    ax.set_title('Position Size Over Time', fontsize=14, fontweight='bold')
    ax.set_xlabel('Time')
    ax.set_ylabel('Position Size')
    ax.grid(True, alpha=0.3)
    
    plt.tight_layout()
    return fig


def plot_trade_distribution(trades_df: pd.DataFrame, figsize: Tuple[int, int] = (14, 10)):
    """Plot trade PnL distribution"""
    if len(trades_df) == 0:
        print("No trades to plot")
        return None
    
    fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=figsize)
    
    ax1.hist(trades_df['pnl'], bins=30, color='skyblue', edgecolor='black', alpha=0.7)
    ax1.axvline(x=0, color='red', linestyle='--', linewidth=2)
    ax1.axvline(x=trades_df['pnl'].mean(), color='green', linestyle='--', 
                linewidth=2, label=f'Mean: ${trades_df["pnl"].mean():.2f}')
    ax1.set_title('Trade PnL Distribution', fontsize=12, fontweight='bold')
    ax1.set_xlabel('PnL ($)')
    ax1.set_ylabel('Frequency')
    ax1.legend()
    ax1.grid(True, alpha=0.3)
    
    cumulative_pnl = trades_df['pnl'].cumsum()
    ax2.plot(range(len(cumulative_pnl)), cumulative_pnl, linewidth=2)
    ax2.fill_between(range(len(cumulative_pnl)), cumulative_pnl, 0, alpha=0.3)
    ax2.set_title('Cumulative PnL by Trade', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Trade Number')
    ax2.set_ylabel('Cumulative PnL ($)')
    ax2.grid(True, alpha=0.3)
    
    wins = len(trades_df[trades_df['pnl'] > 0])
    losses = len(trades_df[trades_df['pnl'] <= 0])
    ax3.pie([wins, losses], labels=['Wins', 'Losses'], autopct='%1.1f%%',
            colors=['green', 'red'], startangle=90)
    ax3.set_title('Win/Loss Ratio', fontsize=12, fontweight='bold')
    
    winning_trades = trades_df[trades_df['pnl'] > 0]['pnl']
    losing_trades = trades_df[trades_df['pnl'] <= 0]['pnl']
    
    box_data = [winning_trades, losing_trades]
    ax4.boxplot(box_data, labels=['Winning Trades', 'Losing Trades'], 
                patch_artist=True)
    ax4.set_title('PnL Distribution by Outcome', fontsize=12, fontweight='bold')
    ax4.set_ylabel('PnL ($)')
    ax4.grid(True, alpha=0.3)
    
    plt.tight_layout()
    return fig


def plot_rolling_metrics(pnl_df: pd.DataFrame, window: int = 20, 
                         figsize: Tuple[int, int] = (14, 10)):
    """Plot rolling performance metrics"""
    if len(pnl_df) < window:
        print(f"Not enough data for rolling window of {window}")
        return None
    
    fig, (ax1, ax2, ax3) = plt.subplots(3, 1, figsize=figsize)
    
    returns = pnl_df['total_pnl'].diff()
    rolling_mean = returns.rolling(window=window).mean()
    rolling_std = returns.rolling(window=window).std()
    rolling_sharpe = np.sqrt(252) * (rolling_mean / rolling_std)
    
    ax1.plot(pnl_df['timestamp'], rolling_mean, linewidth=2)
    ax1.axhline(y=0, color='red', linestyle='--', alpha=0.3)
    ax1.set_title(f'Rolling Mean Return (Window={window})', fontsize=12, fontweight='bold')
    ax1.set_ylabel('Return ($)')
    ax1.grid(True, alpha=0.3)
    
    ax2.plot(pnl_df['timestamp'], rolling_std, linewidth=2, color='orange')
    ax2.set_title(f'Rolling Volatility (Window={window})', fontsize=12, fontweight='bold')
    ax2.set_ylabel('Std Dev ($)')
    ax2.grid(True, alpha=0.3)
    
    ax3.plot(pnl_df['timestamp'], rolling_sharpe, linewidth=2, color='green')
    ax3.axhline(y=0, color='red', linestyle='--', alpha=0.3)
    ax3.set_title(f'Rolling Sharpe Ratio (Window={window})', fontsize=12, fontweight='bold')
    ax3.set_xlabel('Time')
    ax3.set_ylabel('Sharpe Ratio')
    ax3.grid(True, alpha=0.3)
    
    plt.tight_layout()
    return fig


def create_performance_dashboard(pnl_df: pd.DataFrame, trades_df: pd.DataFrame,
                                 metrics: dict, figsize: Tuple[int, int] = (18, 12)):
    """Create comprehensive performance dashboard"""
    fig = plt.figure(figsize=figsize)
    gs = fig.add_gridspec(3, 3, hspace=0.3, wspace=0.3)
    
    # Cumulative PnL
    ax1 = fig.add_subplot(gs[0, :2])
    ax1.plot(pnl_df['timestamp'], pnl_df['total_pnl'], linewidth=2)
    ax1.fill_between(pnl_df['timestamp'], pnl_df['total_pnl'], 0, alpha=0.3)
    ax1.axhline(y=0, color='red', linestyle='--', alpha=0.3)
    ax1.set_title('Cumulative PnL', fontsize=12, fontweight='bold')
    ax1.set_ylabel('PnL ($)')
    ax1.grid(True, alpha=0.3)
    
    # Metrics table
    ax2 = fig.add_subplot(gs[0, 2])
    ax2.axis('off')
    
    metrics_text = "Performance Metrics\n" + "="*25 + "\n"
    key_metrics = ['Total PnL', 'Sharpe Ratio', 'Max Drawdown', 
                   'Win Rate', 'Total Trades']
    
    for key in key_metrics:
        if key in metrics:
            value = metrics[key]
            if isinstance(value, float):
                if 'Ratio' in key:
                    metrics_text += f"{key}: {value:.3f}\n"
                elif '%' in key or 'Rate' in key:
                    metrics_text += f"{key}: {value:.1f}%\n"
                else:
                    metrics_text += f"{key}: ${value:,.0f}\n"
            else:
                metrics_text += f"{key}: {value}\n"
    
    ax2.text(0.1, 0.5, metrics_text, fontsize=10, verticalalignment='center',
             family='monospace', bbox=dict(boxstyle='round', facecolor='wheat', alpha=0.5))
    
    # Drawdown
    ax3 = fig.add_subplot(gs[1, :2])
    cummax = pnl_df['total_pnl'].cummax()
    drawdown = pnl_df['total_pnl'] - cummax
    ax3.fill_between(pnl_df['timestamp'], drawdown, 0, color='red', alpha=0.3)
    ax3.set_title('Drawdown', fontsize=12, fontweight='bold')
    ax3.set_ylabel('Drawdown ($)')
    ax3.grid(True, alpha=0.3)
    
    # Position distribution
    ax4 = fig.add_subplot(gs[1, 2])
    position_counts = pnl_df['position'].value_counts().sort_index()
    ax4.bar(position_counts.index, position_counts.values, 
            color=['red' if x < 0 else 'green' if x > 0 else 'gray' 
                   for x in position_counts.index])
    ax4.set_title('Position Distribution', fontsize=12, fontweight='bold')
    ax4.set_xlabel('Position Size')
    ax4.set_ylabel('Frequency')
    ax4.grid(True, alpha=0.3, axis='y')
    
    if len(trades_df) > 0:
        ax5 = fig.add_subplot(gs[2, 0])
        ax5.hist(trades_df['pnl'], bins=20, color='skyblue', edgecolor='black', alpha=0.7)
        ax5.axvline(x=0, color='red', linestyle='--', linewidth=2)
        ax5.set_title('Trade PnL Distribution', fontsize=12, fontweight='bold')
        ax5.set_xlabel('PnL ($)')
        ax5.set_ylabel('Frequency')
        ax5.grid(True, alpha=0.3)
        
        ax6 = fig.add_subplot(gs[2, 1])
        wins = len(trades_df[trades_df['pnl'] > 0])
        losses = len(trades_df[trades_df['pnl'] <= 0])
        ax6.pie([wins, losses], labels=['Wins', 'Losses'], autopct='%1.1f%%',
                colors=['green', 'red'], startangle=90)
        ax6.set_title('Win/Loss Ratio', fontsize=12, fontweight='bold')
        
        ax7 = fig.add_subplot(gs[2, 2])
        cumulative_trade_pnl = trades_df['pnl'].cumsum()
        ax7.plot(range(len(cumulative_trade_pnl)), cumulative_trade_pnl, linewidth=2)
        ax7.set_title('Cumulative PnL by Trade', fontsize=12, fontweight='bold')
        ax7.set_xlabel('Trade #')
        ax7.set_ylabel('Cumulative PnL ($)')
        ax7.grid(True, alpha=0.3)
    
    plt.suptitle('Strategy Performance Dashboard', fontsize=16, fontweight='bold', y=0.995)
    
    return fig

