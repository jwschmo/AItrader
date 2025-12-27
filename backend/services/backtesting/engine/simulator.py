"""
Backtesting Engine - Historical Strategy Simulation
"""
import numpy as np
from datetime import datetime, timedelta
from typing import List, Dict, Optional
from dataclasses import dataclass


@dataclass
class Trade:
    """Represents a single trade in the backtest"""
    entry_date: datetime
    exit_date: datetime
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    pnl_percent: float
    strategy_type: str
    ticker: str


@dataclass
class PerformanceMetrics:
    """Performance metrics for backtested strategy"""
    total_return: float
    total_return_percent: float
    sharpe_ratio: float
    max_drawdown: float
    max_drawdown_percent: float
    win_rate: float
    profit_factor: float
    total_trades: int
    winning_trades: int
    losing_trades: int
    average_win: float
    average_loss: float
    largest_win: float
    largest_loss: float
    avg_trade_duration_days: float
    initial_capital: float
    final_capital: float
    equity_curve: List[Dict[str, float]]


class BacktestSimulator:
    """Simulates trading strategies on historical data"""

    def __init__(self, initial_capital: float = 100000.0):
        self.initial_capital = initial_capital
        self.capital = initial_capital
        self.trades: List[Trade] = []
        self.equity_curve: List[Dict[str, float]] = []

    def simulate_iron_condor_strategy(
        self,
        ticker: str,
        start_date: datetime,
        end_date: datetime,
        spot_prices: List[float],
        volatilities: List[float],
        days: List[datetime]
    ) -> PerformanceMetrics:
        """
        Simulate Iron Condor strategy over historical period

        Strategy: Sell iron condor monthly, hold to expiration (45 days)
        Entry: First trading day of each month
        Exit: 45 days later or at 50% profit/loss
        """
        self.capital = self.initial_capital
        self.trades = []
        self.equity_curve = []

        # Simulate trades month by month
        current_date = start_date
        positions = []

        for i, day in enumerate(days):
            # Check for position exits
            positions_to_remove = []
            for pos in positions:
                days_held = (day - pos['entry_date']).days

                # Exit conditions: 45 days or hit profit/loss targets
                if days_held >= 45:
                    exit_pnl = self._calculate_iron_condor_pnl(
                        pos['entry_price'],
                        spot_prices[i],
                        pos['premium_collected'],
                        expired=True
                    )
                    self._close_position(pos, day, spot_prices[i], exit_pnl)
                    positions_to_remove.append(pos)
                elif abs(pos['current_pnl']) > abs(pos['premium_collected'] * 0.5):
                    # Exit if 50% profit target or loss limit
                    exit_pnl = pos['current_pnl']
                    self._close_position(pos, day, spot_prices[i], exit_pnl)
                    positions_to_remove.append(pos)
                else:
                    # Update current P&L
                    pos['current_pnl'] = self._calculate_iron_condor_pnl(
                        pos['entry_price'],
                        spot_prices[i],
                        pos['premium_collected'],
                        expired=False
                    )

            for pos in positions_to_remove:
                positions.remove(pos)

            # Enter new position on first day of month
            if day.day == 1 or (i > 0 and day.month != days[i-1].month):
                if len(positions) < 3:  # Max 3 concurrent positions
                    premium = self._calculate_iron_condor_premium(
                        spot_prices[i],
                        volatilities[i]
                    )
                    position = {
                        'entry_date': day,
                        'entry_price': spot_prices[i],
                        'premium_collected': premium,
                        'current_pnl': 0,
                        'quantity': 1,
                        'ticker': ticker
                    }
                    positions.append(position)

            # Track equity curve
            open_pnl = sum(pos['current_pnl'] for pos in positions)
            self.equity_curve.append({
                'date': day.isoformat(),
                'equity': self.capital + open_pnl,
                'open_positions': len(positions)
            })

        # Close any remaining positions
        for pos in positions:
            exit_pnl = self._calculate_iron_condor_pnl(
                pos['entry_price'],
                spot_prices[-1],
                pos['premium_collected'],
                expired=True
            )
            self._close_position(pos, days[-1], spot_prices[-1], exit_pnl)

        return self._calculate_metrics()

    def simulate_calendar_spread_strategy(
        self,
        ticker: str,
        start_date: datetime,
        end_date: datetime,
        spot_prices: List[float],
        volatilities: List[float],
        days: List[datetime]
    ) -> PerformanceMetrics:
        """Simulate Calendar Spread strategy"""
        self.capital = self.initial_capital
        self.trades = []
        self.equity_curve = []

        positions = []

        for i, day in enumerate(days):
            # Exit positions after 30 days
            positions_to_remove = []
            for pos in positions:
                days_held = (day - pos['entry_date']).days
                if days_held >= 30:
                    exit_pnl = self._calculate_calendar_pnl(
                        pos['entry_price'],
                        spot_prices[i],
                        pos['debit_paid']
                    )
                    self._close_position(pos, day, spot_prices[i], exit_pnl)
                    positions_to_remove.append(pos)

            for pos in positions_to_remove:
                positions.remove(pos)

            # Enter new position every 2 weeks
            if i % 10 == 0 and len(positions) < 4:
                debit = self._calculate_calendar_debit(
                    spot_prices[i],
                    volatilities[i]
                )
                position = {
                    'entry_date': day,
                    'entry_price': spot_prices[i],
                    'debit_paid': debit,
                    'quantity': 1,
                    'ticker': ticker
                }
                positions.append(position)

            # Track equity
            open_pnl = sum(
                self._calculate_calendar_pnl(p['entry_price'], spot_prices[i], p['debit_paid'])
                for p in positions
            )
            self.equity_curve.append({
                'date': day.isoformat(),
                'equity': self.capital + open_pnl,
                'open_positions': len(positions)
            })

        # Close remaining
        for pos in positions:
            exit_pnl = self._calculate_calendar_pnl(
                pos['entry_price'],
                spot_prices[-1],
                pos['debit_paid']
            )
            self._close_position(pos, days[-1], spot_prices[-1], exit_pnl)

        return self._calculate_metrics()

    def _calculate_iron_condor_premium(self, spot_price: float, volatility: float) -> float:
        """Estimate premium collected for iron condor"""
        # Simplified: premium roughly 2-3% of spot price for 5-wide spreads
        base_premium = spot_price * 0.025 * volatility / 0.15
        return base_premium * 100  # Per contract

    def _calculate_iron_condor_pnl(
        self,
        entry_price: float,
        current_price: float,
        premium: float,
        expired: bool
    ) -> float:
        """Calculate P&L for iron condor position"""
        wing_width = 10.0  # $10 wide spreads

        if expired:
            # At expiration
            if abs(current_price - entry_price) > wing_width:
                # Max loss scenario
                return -wing_width * 100 + premium
            else:
                # Keep premium
                return premium
        else:
            # Estimate P&L based on price movement
            price_move_percent = abs(current_price - entry_price) / entry_price
            if price_move_percent > 0.05:
                # Losing money
                loss_factor = min(price_move_percent / 0.1, 1.0)
                return premium - (wing_width * 100 * loss_factor)
            else:
                # Gaining as time decays
                return premium * 0.5  # Rough estimate

    def _calculate_calendar_debit(self, spot_price: float, volatility: float) -> float:
        """Estimate debit paid for calendar spread"""
        return spot_price * 0.015 * volatility / 0.15 * 100

    def _calculate_calendar_pnl(
        self,
        entry_price: float,
        current_price: float,
        debit: float
    ) -> float:
        """Calculate P&L for calendar spread"""
        # Calendar spread profits from time decay when price stable
        price_move_percent = abs(current_price - entry_price) / entry_price

        if price_move_percent < 0.02:
            # Price stayed stable - profit
            return debit * 0.3  # 30% profit
        elif price_move_percent < 0.05:
            # Small move - breakeven
            return 0
        else:
            # Large move - loss
            return -debit * 0.5

    def _close_position(
        self,
        position: Dict,
        exit_date: datetime,
        exit_price: float,
        pnl: float
    ):
        """Close position and record trade"""
        self.capital += pnl

        trade = Trade(
            entry_date=position['entry_date'],
            exit_date=exit_date,
            entry_price=position['entry_price'],
            exit_price=exit_price,
            quantity=position['quantity'],
            pnl=pnl,
            pnl_percent=(pnl / abs(position.get('premium_collected', position.get('debit_paid', 1000)))) * 100,
            strategy_type='iron_condor' if 'premium_collected' in position else 'calendar_spread',
            ticker=position['ticker']
        )
        self.trades.append(trade)

    def _calculate_metrics(self) -> PerformanceMetrics:
        """Calculate performance metrics from trades"""
        if not self.trades:
            return self._empty_metrics()

        # Basic stats
        total_pnl = sum(t.pnl for t in self.trades)
        total_return_pct = (total_pnl / self.initial_capital) * 100

        # Win/loss stats
        winning_trades = [t for t in self.trades if t.pnl > 0]
        losing_trades = [t for t in self.trades if t.pnl < 0]

        win_rate = len(winning_trades) / len(self.trades) * 100

        avg_win = np.mean([t.pnl for t in winning_trades]) if winning_trades else 0
        avg_loss = np.mean([t.pnl for t in losing_trades]) if losing_trades else 0

        largest_win = max([t.pnl for t in winning_trades]) if winning_trades else 0
        largest_loss = min([t.pnl for t in losing_trades]) if losing_trades else 0

        # Profit factor
        gross_profit = sum(t.pnl for t in winning_trades)
        gross_loss = abs(sum(t.pnl for t in losing_trades))
        profit_factor = gross_profit / gross_loss if gross_loss > 0 else 999.99

        # Sharpe ratio (simplified)
        returns = [t.pnl / self.initial_capital for t in self.trades]
        sharpe = (np.mean(returns) / np.std(returns)) * np.sqrt(252) if np.std(returns) > 0 else 0

        # Max drawdown
        equity_values = [e['equity'] for e in self.equity_curve]
        peak = equity_values[0]
        max_dd = 0
        for equity in equity_values:
            if equity > peak:
                peak = equity
            drawdown = peak - equity
            if drawdown > max_dd:
                max_dd = drawdown

        max_dd_pct = (max_dd / peak) * 100 if peak > 0 else 0

        # Average trade duration
        durations = [(t.exit_date - t.entry_date).days for t in self.trades]
        avg_duration = np.mean(durations) if durations else 0

        return PerformanceMetrics(
            total_return=total_pnl,
            total_return_percent=total_return_pct,
            sharpe_ratio=sharpe,
            max_drawdown=max_dd,
            max_drawdown_percent=max_dd_pct,
            win_rate=win_rate,
            profit_factor=profit_factor,
            total_trades=len(self.trades),
            winning_trades=len(winning_trades),
            losing_trades=len(losing_trades),
            average_win=avg_win,
            average_loss=avg_loss,
            largest_win=largest_win,
            largest_loss=largest_loss,
            avg_trade_duration_days=avg_duration,
            initial_capital=self.initial_capital,
            final_capital=self.capital,
            equity_curve=self.equity_curve
        )

    def _empty_metrics(self) -> PerformanceMetrics:
        """Return empty metrics when no trades"""
        return PerformanceMetrics(
            total_return=0, total_return_percent=0, sharpe_ratio=0,
            max_drawdown=0, max_drawdown_percent=0, win_rate=0,
            profit_factor=0, total_trades=0, winning_trades=0,
            losing_trades=0, average_win=0, average_loss=0,
            largest_win=0, largest_loss=0, avg_trade_duration_days=0,
            initial_capital=self.initial_capital,
            final_capital=self.initial_capital,
            equity_curve=[]
        )
