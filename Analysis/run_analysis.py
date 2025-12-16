"""
Order Book Imbalance Momentum Strategy - Comprehensive Analysis Script

This script performs the same analysis as the Jupyter notebook,
but can be run directly from command line.

Usage:
    python run_analysis.py [--strategy NAME] [--date DATE]

Author: Strategy Studio User
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns
from datetime import datetime
import argparse
import sys
import os

# Add utils to path
sys.path.append('../utils')
from performance_metrics import calculate_all_metrics, print_metrics_table
from visualization import (plot_pnl_and_drawdown, plot_position_over_time, 
                          plot_trade_distribution, plot_rolling_metrics,
                          create_performance_dashboard)

plt.style.use('seaborn-v0_8-darkgrid')
sns.set_palette("husl")


def load_data(strategy_name="OrderBookImbalanceMomentum", date_str="2021-11-05"):
    """Load backtest results from files"""
    
    print("Loading backtest results...")
    
    try:
        pnl_file = f"Results/{strategy_name}_{date_str}_pnl.csv"
        pnl_df = pd.read_csv(pnl_file)
        pnl_df['timestamp'] = pd.to_datetime(pnl_df['Time'] if 'Time' in pnl_df.columns else pnl_df['timestamp'])
        
        fills_file = f"Results/{strategy_name}_{date_str}_fill.csv"
        fills_df = pd.read_csv(fills_file)
        fills_df['timestamp'] = pd.to_datetime(fills_df['TradeTime'] if 'TradeTime' in fills_df.columns else fills_df['timestamp'])
        
        print(f"✓ Loaded Strategy Studio results:")
        print(f"  PnL records: {len(pnl_df)}")
        print(f"  Fill records: {len(fills_df)}")
        
        return pnl_df, fills_df
        
    except FileNotFoundError:
        print("Strategy Studio files not found. Trying Python backtest results...")
        
        try:
            pnl_df = pd.read_csv('backtest_performance.csv')
            pnl_df['timestamp'] = pd.to_datetime(pnl_df['timestamp'])
            
            fills_df = pd.read_csv('backtest_trades.csv')
            fills_df['timestamp'] = pd.to_datetime(fills_df['timestamp'])
            
            print(f"✓ Loaded Python backtest results:")
            print(f"  PnL records: {len(pnl_df)}")
            print(f"  Trade records: {len(fills_df)}")
            
            return pnl_df, fills_df
            
        except FileNotFoundError:
            print("⚠ No backtest results found!")
            print("Please run a backtest first:")
            print("  Python: python backtest_engine.py")
            sys.exit(1)


def prepare_data(pnl_df, fills_df):
    """Standardize column names"""
    
    if 'Cumulative PnL' in pnl_df.columns:
        pnl_df['total_pnl'] = pnl_df['Cumulative PnL']
    
    if 'Position' in pnl_df.columns:
        pnl_df['position'] = pnl_df['Position']
    
    if 'pnl' not in fills_df.columns and 'Price' in fills_df.columns:
        fills_df['pnl'] = 0
    
    return pnl_df, fills_df


def print_data_overview(pnl_df, fills_df):
    """Print data overview"""
    
    print("\n" + "="*70)
    print("DATA SUMMARY")
    print("="*70)
    print(f"Backtest Period: {pnl_df['timestamp'].min()} to {pnl_df['timestamp'].max()}")
    print(f"Duration: {pnl_df['timestamp'].max() - pnl_df['timestamp'].min()}")
    print(f"Total Ticks: {len(pnl_df)}")
    print(f"Total Trades: {len(fills_df)}")
    print("="*70 + "\n")


def analyze_position(pnl_df):
    """Analyze position statistics"""
    
    if 'position' not in pnl_df.columns:
        print("Position data not available\n")
        return
    
    print("\n" + "="*70)
    print("POSITION ANALYSIS")
    print("="*70)
    print(f"Max Long Position: {pnl_df['position'].max()}")
    print(f"Max Short Position: {pnl_df['position'].min()}")
    print(f"Time in Market: {(pnl_df['position'] != 0).sum() / len(pnl_df) * 100:.1f}%")
    print(f"Time Long: {(pnl_df['position'] > 0).sum() / len(pnl_df) * 100:.1f}%")
    print(f"Time Short: {(pnl_df['position'] < 0).sum() / len(pnl_df) * 100:.1f}%")
    print(f"Time Flat: {(pnl_df['position'] == 0).sum() / len(pnl_df) * 100:.1f}%")
    print("="*70 + "\n")


def analyze_trades(fills_df):
    """Analyze trade statistics"""
    
    if len(fills_df) == 0 or 'pnl' not in fills_df.columns:
        print("Trade PnL data not available\n")
        return
    
    winning_trades = fills_df[fills_df['pnl'] > 0]
    losing_trades = fills_df[fills_df['pnl'] <= 0]
    
    print("\n" + "="*70)
    print("TRADE ANALYSIS")
    print("="*70)
    print(f"Winning Trades: {len(winning_trades)} ({len(winning_trades)/len(fills_df)*100:.1f}%)")
    print(f"Losing Trades: {len(losing_trades)} ({len(losing_trades)/len(fills_df)*100:.1f}%)")
    print(f"Average Winner: ${winning_trades['pnl'].mean():.2f}" if len(winning_trades) > 0 else "No winners")
    print(f"Average Loser: ${losing_trades['pnl'].mean():.2f}" if len(losing_trades) > 0 else "No losers")
    print("="*70 + "\n")


def print_assessment(metrics):
    """Print strategy assessment"""
    
    print("\n" + "="*70)
    print("STRATEGY ASSESSMENT")
    print("="*70)
    
    if metrics.get('Sharpe Ratio', 0) > 1.5:
        print("✓ STRONG: Excellent risk-adjusted returns (Sharpe > 1.5)")
    elif metrics.get('Sharpe Ratio', 0) > 1.0:
        print("✓ GOOD: Good risk-adjusted returns (Sharpe > 1.0)")
    else:
        print("⚠ WEAK: Poor risk-adjusted returns (Sharpe < 1.0)")
    
    print("\nRecommendations:")
    print("-" * 70)
    
    if metrics.get('Total PnL', 0) > 0:
        print("1. Strategy shows profitability - consider parameter optimization")
        print("2. Test on different time periods for robustness")
    else:
        print("1. Strategy unprofitable - review signal generation logic")
        print("2. Consider tightening entry criteria")
    
    print("="*70 + "\n")


def main():
    """Main analysis routine"""
    
    parser = argparse.ArgumentParser(description='Analyze strategy backtest results')
    parser.add_argument('--strategy', default='OrderBookImbalanceMomentum', help='Strategy name')
    parser.add_argument('--date', default='2021-11-05', help='Backtest date')
    parser.add_argument('--no-plots', action='store_true', help='Skip plots')
    parser.add_argument('--save-plots', action='store_true', help='Save plots to files')
    
    args = parser.parse_args()
    
    print("\n" + "="*70)
    print("ORDER BOOK IMBALANCE MOMENTUM STRATEGY - ANALYSIS")
    print("="*70 + "\n")
    
    pnl_df, fills_df = load_data(args.strategy, args.date)
    pnl_df, fills_df = prepare_data(pnl_df, fills_df)
    
    print_data_overview(pnl_df, fills_df)
    
    metrics = calculate_all_metrics(pnl_df, fills_df, risk_free_rate=0.04)
    print_metrics_table(metrics)
    
    analyze_position(pnl_df)
    analyze_trades(fills_df)
    print_assessment(metrics)
    
    if not args.no_plots:
        print("Generating visualizations...")
        
        try:
            fig1 = plot_pnl_and_drawdown(pnl_df, figsize=(16, 10))
            if args.save_plots:
                fig1.savefig('pnl_and_drawdown.png', dpi=300, bbox_inches='tight')
                print("✓ Saved: pnl_and_drawdown.png")
            
            if 'position' in pnl_df.columns:
                fig2 = plot_position_over_time(pnl_df, figsize=(16, 6))
                if args.save_plots:
                    fig2.savefig('position_over_time.png', dpi=300, bbox_inches='tight')
            
            if len(fills_df) > 0 and 'pnl' in fills_df.columns:
                fig3 = plot_trade_distribution(fills_df, figsize=(16, 10))
                if args.save_plots:
                    fig3.savefig('trade_distribution.png', dpi=300, bbox_inches='tight')
            
            fig4 = create_performance_dashboard(pnl_df, fills_df, metrics, figsize=(20, 14))
            if args.save_plots:
                fig4.savefig('performance_dashboard.png', dpi=300, bbox_inches='tight')
            
            if not args.save_plots:
                print("\nDisplaying plots...")
                plt.show()
        
        except Exception as e:
            print(f"Error generating plots: {e}")
    
    metrics_df = pd.DataFrame([metrics]).T
    metrics_df.columns = ['Value']
    metrics_df.to_csv('strategy_metrics_summary.csv')
    print("✓ Metrics exported to: strategy_metrics_summary.csv")
    
    print("\n" + "="*70)
    print("ANALYSIS COMPLETE")
    print("="*70 + "\n")


if __name__ == "__main__":
    main()

