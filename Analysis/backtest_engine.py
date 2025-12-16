"""
Order Book Imbalance Momentum Strategy - Python Backtest Engine

This module provides a Python implementation of the strategy for rapid prototyping
and parameter optimization. It mirrors the C++ implementation logic.

Author: Strategy Studio User
Date: 2024
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Tuple, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='[%(asctime)s] %(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


class Side(Enum):
    """Order side enumeration"""
    BUY = 1
    SELL = -1
    FLAT = 0


class OrderStatus(Enum):
    """Order status enumeration"""
    PENDING = "pending"
    FILLED = "filled"
    CANCELLED = "cancelled"
    REJECTED = "rejected"


@dataclass
class Position:
    """Position tracking data structure"""
    size: float = 0.0              # Current position size (positive = long, negative = short)
    avg_entry_price: float = 0.0   # Average entry price
    unrealized_pnl: float = 0.0    # Unrealized P&L
    realized_pnl: float = 0.0      # Realized P&L
    
    def is_flat(self) -> bool:
        """Check if position is flat"""
        return abs(self.size) < 1e-6
    
    def is_long(self) -> bool:
        """Check if position is long"""
        return self.size > 1e-6
    
    def is_short(self) -> bool:
        """Check if position is short"""
        return self.size < -1e-6


@dataclass
class Trade:
    """Trade record"""
    timestamp: datetime
    symbol: str
    side: Side
    price: float
    size: float
    pnl: float = 0.0
    commission: float = 0.0
    

@dataclass
class Order:
    """Order tracking"""
    order_id: int
    timestamp: datetime
    symbol: str
    side: Side
    size: float
    order_type: str  # 'market' or 'limit'
    limit_price: Optional[float] = None
    status: OrderStatus = OrderStatus.PENDING
    filled_price: Optional[float] = None
    filled_time: Optional[datetime] = None


class InstrumentState:
    """State tracking for each instrument"""
    
    class Status(Enum):
        """Trading state machine"""
        IDLE = "idle"
        SIGNAL_ACTIVE = "signal_active"
        IN_POSITION = "in_position"
        EXITING = "exiting"
        COOLDOWN = "cooldown"
    
    def __init__(self):
        self.status = self.Status.IDLE
        self.position_side = 0  # 1 = long, -1 = short, 0 = flat
        self.entry_price = 0.0
        self.entry_time = None
        self.target_price = 0.0
        self.stop_loss_price = 0.0
        
        # Signal tracking
        self.consecutive_signal_ticks = 0
        self.last_signal = 0
        
        # Risk tracking
        self.daily_pnl = 0.0
        self.consecutive_losses = 0
        
        # Data windows
        self.imbalance_history = []
        self.price_history = []


class OrderBookImbalanceMomentumBacktest:
    """
    Python implementation of Order Book Imbalance Momentum Strategy
    
    This class provides a backtesting engine that mirrors the C++ strategy logic.
    """
    
    def __init__(self, **params):
        """
        Initialize backtest engine with strategy parameters
        
        Args:
            **params: Strategy parameters (see config/strategy_params.yaml)
        """
        # Signal generation parameters
        self.book_depth = params.get('book_depth', 5)
        self.imbalance_window = params.get('imbalance_window', 20)
        self.signal_threshold = params.get('signal_threshold', 1.5)
        self.confirmation_ticks = params.get('confirmation_ticks', 3)
        self.min_volatility = params.get('min_volatility', 0.0001)
        
        # Execution parameters
        self.target_ticks = params.get('target_ticks', 2.0)
        self.max_loss_ticks = params.get('max_loss_ticks', 3.0)
        self.max_hold_seconds = params.get('max_hold_seconds', 30)
        
        # Risk management parameters
        self.max_position = params.get('max_position', 100)
        self.account_risk_per_trade = params.get('account_risk_per_trade', 0.002)
        self.max_daily_loss = params.get('max_daily_loss', 5000.0)
        self.max_spread_ticks = params.get('max_spread_ticks', 5.0)
        self.max_consecutive_losses = params.get('max_consecutive_losses', 5)
        
        # Transaction costs
        self.transaction_cost = params.get('transaction_cost', 1.0)
        self.slippage_ticks = params.get('slippage_ticks', 0.5)
        
        # Debug
        self.debug = params.get('debug', False)
        
        # State
        self.position = Position()
        self.cash = params.get('initial_capital', 1000000.0)
        self.instrument_state = InstrumentState()
        
        # History tracking
        self.trades: List[Trade] = []
        self.orders: List[Order] = []
        self.performance_history = {
            'timestamp': [],
            'position': [],
            'unrealized_pnl': [],
            'realized_pnl': [],
            'total_pnl': [],
            'cash': [],
            'equity': []
        }
        
        self.order_id_counter = 0
        
    # ========================================================================
    # SIGNAL GENERATION
    # ========================================================================
    
    def calculate_order_book_imbalance(self, bid_sizes: List[float], 
                                       ask_sizes: List[float]) -> float:
        """
        Calculate order book imbalance from bid/ask sizes
        
        Args:
            bid_sizes: List of bid sizes (up to book_depth levels)
            ask_sizes: List of ask sizes (up to book_depth levels)
            
        Returns:
            Imbalance value in range [-1, 1]
        """
        # Use top N levels
        n = min(self.book_depth, len(bid_sizes), len(ask_sizes))
        
        total_bid = sum(bid_sizes[:n])
        total_ask = sum(ask_sizes[:n])
        
        total = total_bid + total_ask
        if total == 0:
            return 0.0
        
        imbalance = (total_bid - total_ask) / total
        return imbalance
    
    def update_and_calculate_signal(self, imbalance: float) -> float:
        """
        Update imbalance history and calculate standardized signal (z-score)
        
        Args:
            imbalance: Current imbalance value
            
        Returns:
            Z-score of current imbalance
        """
        state = self.instrument_state
        
        # Add to history
        state.imbalance_history.append(imbalance)
        if len(state.imbalance_history) > self.imbalance_window:
            state.imbalance_history.pop(0)
        
        # Need enough data
        if len(state.imbalance_history) < self.imbalance_window:
            return 0.0
        
        # Calculate statistics
        mean = np.mean(state.imbalance_history)
        std = np.std(state.imbalance_history)
        
        if std == 0:
            return 0.0
        
        z_score = (imbalance - mean) / std
        return z_score
    
    def generate_signal(self, z_score: float) -> int:
        """
        Generate trading signal from z-score
        
        Args:
            z_score: Standardized imbalance value
            
        Returns:
            1 for long, -1 for short, 0 for no signal
        """
        # Check volatility filter
        volatility = self.calculate_volatility()
        if volatility < self.min_volatility:
            return 0
        
        # Generate signal
        if z_score > self.signal_threshold:
            return 1  # Long signal
        elif z_score < -self.signal_threshold:
            return -1  # Short signal
        else:
            return 0
    
    def is_signal_confirmed(self, signal: int) -> bool:
        """
        Check if signal is confirmed by consecutive ticks
        
        Args:
            signal: Current signal value
            
        Returns:
            True if signal confirmed
        """
        state = self.instrument_state
        
        if signal == state.last_signal:
            state.consecutive_signal_ticks += 1
        else:
            state.consecutive_signal_ticks = 1
            state.last_signal = signal
        
        return state.consecutive_signal_ticks >= self.confirmation_ticks
    
    # ========================================================================
    # RISK MANAGEMENT
    # ========================================================================
    
    def is_safe_to_trade(self, bid: float, ask: float, tick_size: float) -> bool:
        """
        Perform pre-trade risk checks
        
        Args:
            bid: Current best bid
            ask: Current best ask
            tick_size: Minimum tick size
            
        Returns:
            True if safe to trade
        """
        state = self.instrument_state
        
        # Check spread
        spread = ask - bid
        if spread > self.max_spread_ticks * tick_size:
            if self.debug:
                logger.debug(f"Spread too wide: {spread}")
            return False
        
        # Check position limits
        if abs(self.position.size) >= self.max_position:
            if self.debug:
                logger.debug("Position limit reached")
            return False
        
        # Check daily loss
        if state.daily_pnl < -self.max_daily_loss:
            if self.debug:
                logger.warning(f"Daily loss limit: {state.daily_pnl}")
            return False
        
        # Check consecutive losses
        if state.consecutive_losses >= self.max_consecutive_losses:
            if self.debug:
                logger.warning(f"Consecutive losses: {state.consecutive_losses}")
            return False
        
        return True
    
    def calculate_volatility(self) -> float:
        """Calculate price volatility from recent history"""
        state = self.instrument_state
        
        if len(state.price_history) < 2:
            return 0.0
        
        return np.std(state.price_history)
    
    def calculate_position_size(self, tick_size: float) -> int:
        """
        Calculate position size based on risk parameters
        
        Args:
            tick_size: Minimum tick size
            
        Returns:
            Position size in contracts
        """
        max_loss_dollars = self.max_loss_ticks * tick_size
        
        if max_loss_dollars == 0:
            return 1
        
        risk_amount = self.account_risk_per_trade * self.cash
        position_size = int(risk_amount / max_loss_dollars)
        
        # Clamp to bounds
        position_size = max(1, min(position_size, self.max_position))
        
        return position_size
    
    def should_emergency_flatten(self) -> bool:
        """Check if emergency flatten is needed"""
        state = self.instrument_state
        
        if state.daily_pnl < -self.max_daily_loss:
            return True
        
        if state.consecutive_losses >= self.max_consecutive_losses:
            return True
        
        return False
    
    # ========================================================================
    # TRADING LOGIC
    # ========================================================================
    
    def process_entry(self, timestamp: datetime, signal: int, 
                     price: float, tick_size: float):
        """
        Process entry signal and open position
        
        Args:
            timestamp: Current time
            signal: Trading direction (1 or -1)
            price: Current market price
            tick_size: Minimum tick size
        """
        state = self.instrument_state
        
        # Calculate position size
        size = self.calculate_position_size(tick_size)
        
        # Apply slippage
        if signal == 1:  # Long
            execution_price = price + (self.slippage_ticks * tick_size)
        else:  # Short
            execution_price = price - (self.slippage_ticks * tick_size)
        
        # Update position
        self.position.size = signal * size
        self.position.avg_entry_price = execution_price
        
        # Update state
        state.position_side = signal
        state.entry_price = execution_price
        state.entry_time = timestamp
        
        # Set targets
        if signal == 1:
            state.target_price = execution_price + (self.target_ticks * tick_size)
            state.stop_loss_price = execution_price - (self.max_loss_ticks * tick_size)
        else:
            state.target_price = execution_price - (self.target_ticks * tick_size)
            state.stop_loss_price = execution_price + (self.max_loss_ticks * tick_size)
        
        state.status = InstrumentState.Status.IN_POSITION
        
        # Record trade
        trade = Trade(
            timestamp=timestamp,
            symbol="INSTRUMENT",
            side=Side.BUY if signal == 1 else Side.SELL,
            price=execution_price,
            size=size,
            commission=self.transaction_cost
        )
        self.trades.append(trade)
        
        if self.debug:
            logger.info(f"Entry: {trade.side.name} {size} @ {execution_price:.2f}")
    
    def should_exit(self, timestamp: datetime, current_price: float) -> bool:
        """
        Check if position should be exited
        
        Args:
            timestamp: Current time
            current_price: Current market price
            
        Returns:
            True if should exit
        """
        state = self.instrument_state
        
        if state.status != InstrumentState.Status.IN_POSITION:
            return False
        
        # Take profit check
        if state.position_side == 1:  # Long
            if current_price >= state.target_price:
                if self.debug:
                    logger.info("Take profit hit (long)")
                return True
        else:  # Short
            if current_price <= state.target_price:
                if self.debug:
                    logger.info("Take profit hit (short)")
                return True
        
        # Stop loss check
        if state.position_side == 1:  # Long
            if current_price <= state.stop_loss_price:
                if self.debug:
                    logger.warning("Stop loss hit (long)")
                return True
        else:  # Short
            if current_price >= state.stop_loss_price:
                if self.debug:
                    logger.warning("Stop loss hit (short)")
                return True
        
        # Time-based exit
        if state.entry_time is not None:
            time_held = (timestamp - state.entry_time).total_seconds()
            if time_held >= self.max_hold_seconds:
                if self.debug:
                    logger.info("Max hold time exceeded")
                return True
        
        return False
    
    def process_exit(self, timestamp: datetime, price: float, tick_size: float):
        """
        Process exit and close position
        
        Args:
            timestamp: Current time
            price: Current market price
            tick_size: Minimum tick size
        """
        state = self.instrument_state
        
        if self.position.is_flat():
            return
        
        # Apply slippage
        if self.position.is_long():
            execution_price = price - (self.slippage_ticks * tick_size)
        else:
            execution_price = price + (self.slippage_ticks * tick_size)
        
        # Calculate PnL
        size = abs(self.position.size)
        if self.position.is_long():
            pnl = (execution_price - self.position.avg_entry_price) * size
        else:
            pnl = (self.position.avg_entry_price - execution_price) * size
        
        pnl -= self.transaction_cost  # Deduct commission
        
        # Update position
        self.position.realized_pnl += pnl
        self.position.size = 0
        self.position.avg_entry_price = 0
        
        # Update state
        state.daily_pnl += pnl
        if pnl < 0:
            state.consecutive_losses += 1
        else:
            state.consecutive_losses = 0
        
        state.status = InstrumentState.Status.IDLE
        state.position_side = 0
        state.entry_price = 0
        state.entry_time = None
        
        # Record trade
        trade = Trade(
            timestamp=timestamp,
            symbol="INSTRUMENT",
            side=Side.SELL if self.position.is_long() else Side.BUY,
            price=execution_price,
            size=size,
            pnl=pnl,
            commission=self.transaction_cost
        )
        self.trades.append(trade)
        
        if self.debug:
            logger.info(f"Exit: {trade.side.name} {size} @ {execution_price:.2f} | PnL: {pnl:.2f}")
    
    # ========================================================================
    # MAIN EVENT PROCESSING
    # ========================================================================
    
    def process_tick(self, timestamp: datetime, bid: float, ask: float,
                    bid_sizes: List[float], ask_sizes: List[float],
                    tick_size: float):
        """
        Process a single market tick
        
        Args:
            timestamp: Tick timestamp
            bid: Best bid price
            ask: Best ask price
            bid_sizes: List of bid sizes by level
            ask_sizes: List of ask sizes by level
            tick_size: Minimum tick size
        """
        mid_price = (bid + ask) / 2.0
        state = self.instrument_state
        
        # Update price history
        state.price_history.append(mid_price)
        if len(state.price_history) > self.imbalance_window:
            state.price_history.pop(0)
        
        # Calculate imbalance
        imbalance = self.calculate_order_book_imbalance(bid_sizes, ask_sizes)
        z_score = self.update_and_calculate_signal(imbalance)
        
        # State machine
        if state.status == InstrumentState.Status.IDLE:
            # Check for emergency flatten
            if self.should_emergency_flatten():
                state.status = InstrumentState.Status.COOLDOWN
                return
            
            # Generate signal
            signal = self.generate_signal(z_score)
            
            if signal != 0 and self.is_signal_confirmed(signal):
                if self.is_safe_to_trade(bid, ask, tick_size):
                    self.process_entry(timestamp, signal, mid_price, tick_size)
        
        elif state.status == InstrumentState.Status.IN_POSITION:
            # Update unrealized PnL
            if self.position.is_long():
                self.position.unrealized_pnl = \
                    (mid_price - self.position.avg_entry_price) * self.position.size
            else:
                self.position.unrealized_pnl = \
                    (self.position.avg_entry_price - mid_price) * abs(self.position.size)
            
            # Check exit conditions
            if self.should_exit(timestamp, mid_price):
                self.process_exit(timestamp, mid_price, tick_size)
        
        elif state.status == InstrumentState.Status.COOLDOWN:
            # Simple cooldown - go back to IDLE after a few ticks
            state.status = InstrumentState.Status.IDLE
        
        # Record performance
        self.update_performance_metrics(timestamp, mid_price)
    
    def update_performance_metrics(self, timestamp: datetime, price: float):
        """Update performance tracking"""
        equity = self.cash + self.position.realized_pnl + self.position.unrealized_pnl
        
        self.performance_history['timestamp'].append(timestamp)
        self.performance_history['position'].append(self.position.size)
        self.performance_history['unrealized_pnl'].append(self.position.unrealized_pnl)
        self.performance_history['realized_pnl'].append(self.position.realized_pnl)
        self.performance_history['total_pnl'].append(
            self.position.realized_pnl + self.position.unrealized_pnl
        )
        self.performance_history['cash'].append(self.cash)
        self.performance_history['equity'].append(equity)
    
    # ========================================================================
    # RESULTS AND ANALYSIS
    # ========================================================================
    
    def get_performance_df(self) -> pd.DataFrame:
        """Get performance history as DataFrame"""
        return pd.DataFrame(self.performance_history)
    
    def get_trades_df(self) -> pd.DataFrame:
        """Get trade history as DataFrame"""
        if not self.trades:
            return pd.DataFrame()
        
        trades_data = []
        for trade in self.trades:
            trades_data.append({
                'timestamp': trade.timestamp,
                'symbol': trade.symbol,
                'side': trade.side.name,
                'price': trade.price,
                'size': trade.size,
                'pnl': trade.pnl,
                'commission': trade.commission
            })
        
        return pd.DataFrame(trades_data)
    
    def calculate_metrics(self) -> Dict[str, float]:
        """Calculate performance metrics"""
        perf_df = self.get_performance_df()
        
        if len(perf_df) == 0:
            return {}
        
        total_pnl = perf_df['total_pnl'].iloc[-1] if len(perf_df) > 0 else 0
        
        # Calculate returns
        returns = perf_df['total_pnl'].diff().fillna(0)
        
        # Sharpe ratio (annualized)
        if len(returns) > 1 and returns.std() > 0:
            sharpe = np.sqrt(252 * 6.5 * 3600) * (returns.mean() / returns.std())
        else:
            sharpe = 0
        
        # Max drawdown
        cummax = perf_df['total_pnl'].cummax()
        drawdown = perf_df['total_pnl'] - cummax
        max_drawdown = drawdown.min()
        
        # Trade statistics
        trades_df = self.get_trades_df()
        if len(trades_df) > 0:
            winning_trades = trades_df[trades_df['pnl'] > 0]
            losing_trades = trades_df[trades_df['pnl'] < 0]
            
            win_rate = len(winning_trades) / len(trades_df) if len(trades_df) > 0 else 0
            avg_win = winning_trades['pnl'].mean() if len(winning_trades) > 0 else 0
            avg_loss = losing_trades['pnl'].mean() if len(losing_trades) > 0 else 0
        else:
            win_rate = 0
            avg_win = 0
            avg_loss = 0
        
        return {
            'total_pnl': total_pnl,
            'sharpe_ratio': sharpe,
            'max_drawdown': max_drawdown,
            'total_trades': len(self.trades),
            'win_rate': win_rate,
            'avg_win': avg_win,
            'avg_loss': avg_loss,
            'final_position': self.position.size
        }


def run_backtest_from_csv(csv_file: str, params: Dict) -> OrderBookImbalanceMomentumBacktest:
    """
    Run backtest from CSV file containing market data
    
    Args:
        csv_file: Path to CSV file with columns:
                 timestamp, bid, ask, bid_size_1, ..., ask_size_1, ...
        params: Strategy parameters
        
    Returns:
        Backtest engine with results
    """
    logger.info(f"Loading data from {csv_file}...")
    df = pd.read_csv(csv_file)
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    
    engine = OrderBookImbalanceMomentumBacktest(**params)
    
    logger.info(f"Running backtest on {len(df)} ticks...")
    
    for idx, row in df.iterrows():
        # Extract order book data
        bid_sizes = [row.get(f'bid_size_{i}', 0) for i in range(1, engine.book_depth + 1)]
        ask_sizes = [row.get(f'ask_size_{i}', 0) for i in range(1, engine.book_depth + 1)]
        
        engine.process_tick(
            timestamp=row['timestamp'],
            bid=row['bid'],
            ask=row['ask'],
            bid_sizes=bid_sizes,
            ask_sizes=ask_sizes,
            tick_size=row.get('tick_size', 0.01)
        )
        
        if idx % 1000 == 0:
            logger.info(f"Processed {idx}/{len(df)} ticks")
    
    logger.info("Backtest complete!")
    
    # Print summary
    metrics = engine.calculate_metrics()
    logger.info("\n" + "=" * 60)
    logger.info("BACKTEST RESULTS")
    logger.info("=" * 60)
    for key, value in metrics.items():
        logger.info(f"{key:20s}: {value:12.4f}")
    logger.info("=" * 60)
    
    return engine


# ============================================================================
# MAIN
# ============================================================================

if __name__ == "__main__":
    # Example usage with synthetic data
    logger.info("Running example backtest with synthetic data...")
    
    # Generate synthetic market data
    np.random.seed(42)
    n_ticks = 1000
    
    timestamps = pd.date_range(start='2021-11-05 09:30:00', periods=n_ticks, freq='1S')
    base_price = 100.0
    
    # Random walk price
    price_changes = np.random.normal(0, 0.01, n_ticks).cumsum()
    mid_prices = base_price + price_changes
    
    # Synthetic market data
    synthetic_data = []
    for i, ts in enumerate(timestamps):
        mid = mid_prices[i]
        spread = 0.02
        
        synthetic_data.append({
            'timestamp': ts,
            'bid': mid - spread/2,
            'ask': mid + spread/2,
            'bid_size_1': np.random.uniform(10, 100),
            'bid_size_2': np.random.uniform(5, 50),
            'bid_size_3': np.random.uniform(5, 50),
            'bid_size_4': np.random.uniform(5, 50),
            'bid_size_5': np.random.uniform(5, 50),
            'ask_size_1': np.random.uniform(10, 100),
            'ask_size_2': np.random.uniform(5, 50),
            'ask_size_3': np.random.uniform(5, 50),
            'ask_size_4': np.random.uniform(5, 50),
            'ask_size_5': np.random.uniform(5, 50),
            'tick_size': 0.01
        })
    
    df = pd.DataFrame(synthetic_data)
    df.to_csv('synthetic_market_data.csv', index=False)
    
    # Run backtest
    params = {
        'book_depth': 5,
        'imbalance_window': 20,
        'signal_threshold': 1.5,
        'confirmation_ticks': 3,
        'min_volatility': 0.0001,
        'target_ticks': 2.0,
        'max_loss_ticks': 3.0,
        'max_hold_seconds': 30,
        'max_position': 100,
        'account_risk_per_trade': 0.002,
        'max_daily_loss': 5000.0,
        'max_spread_ticks': 5.0,
        'max_consecutive_losses': 5,
        'transaction_cost': 1.0,
        'slippage_ticks': 0.5,
        'initial_capital': 1000000.0,
        'debug': False
    }
    
    engine = run_backtest_from_csv('synthetic_market_data.csv', params)
    
    # Save results
    engine.get_performance_df().to_csv('backtest_performance.csv', index=False)
    engine.get_trades_df().to_csv('backtest_trades.csv', index=False)
    
    logger.info("Results saved to backtest_performance.csv and backtest_trades.csv")

