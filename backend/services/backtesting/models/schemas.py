"""
Pydantic models for Backtesting API
"""
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime


class BacktestRequest(BaseModel):
    """Request model for running a backtest"""
    ticker: str = Field(..., description="Stock ticker symbol")
    strategy_type: str = Field(..., description="Strategy type (iron_condor, calendar_spread)")
    start_date: str = Field(..., description="Backtest start date (YYYY-MM-DD)")
    end_date: str = Field(..., description="Backtest end date (YYYY-MM-DD)")
    initial_capital: float = Field(default=100000.0, description="Starting capital")
    average_volatility: Optional[float] = Field(default=0.15, description="Average implied volatility")


class TradeResult(BaseModel):
    """Individual trade result"""
    entry_date: str
    exit_date: str
    entry_price: float
    exit_price: float
    quantity: int
    pnl: float
    pnl_percent: float
    strategy_type: str
    ticker: str


class EquityPoint(BaseModel):
    """Equity curve data point"""
    date: str
    equity: float
    open_positions: int


class PerformanceResponse(BaseModel):
    """Performance metrics response"""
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


class BacktestResponse(BaseModel):
    """Complete backtest response"""
    ticker: str
    strategy_type: str
    start_date: str
    end_date: str
    performance: PerformanceResponse
    equity_curve: List[EquityPoint]
    trades: List[TradeResult]
    summary: str
