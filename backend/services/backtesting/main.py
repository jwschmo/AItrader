"""
Backtesting Service - Historical Strategy Simulation
Port: 8007
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime, timedelta
import numpy as np
import sys
from pathlib import Path

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from engine.simulator import BacktestSimulator, Trade
from models.schemas import (
    BacktestRequest,
    BacktestResponse,
    PerformanceResponse,
    TradeResult,
    EquityPoint
)

app = FastAPI(
    title="Backtesting Service",
    description="Historical strategy simulation and performance analysis",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://localhost:3001"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "service": "backtesting"}


@app.post("/api/v1/backtest", response_model=BacktestResponse)
async def run_backtest(request: BacktestRequest) -> BacktestResponse:
    """
    Run a backtest for a given strategy over a historical period

    Generates synthetic historical data and simulates strategy performance
    """
    try:
        # Parse dates
        start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
        end_date = datetime.strptime(request.end_date, "%Y-%m-%d")

        if start_date >= end_date:
            raise HTTPException(400, "Start date must be before end date")

        # Generate synthetic historical data
        days_list, spot_prices, volatilities = _generate_historical_data(
            request.ticker,
            start_date,
            end_date,
            request.average_volatility
        )

        # Initialize simulator
        simulator = BacktestSimulator(initial_capital=request.initial_capital)

        # Run appropriate strategy simulation
        if request.strategy_type == "iron_condor":
            metrics = simulator.simulate_iron_condor_strategy(
                request.ticker,
                start_date,
                end_date,
                spot_prices,
                volatilities,
                days_list
            )
        elif request.strategy_type == "calendar_spread":
            metrics = simulator.simulate_calendar_spread_strategy(
                request.ticker,
                start_date,
                end_date,
                spot_prices,
                volatilities,
                days_list
            )
        else:
            raise HTTPException(400, f"Unknown strategy type: {request.strategy_type}")

        # Convert trades to response format
        trades_response = [
            TradeResult(
                entry_date=t.entry_date.isoformat(),
                exit_date=t.exit_date.isoformat(),
                entry_price=t.entry_price,
                exit_price=t.exit_price,
                quantity=t.quantity,
                pnl=round(t.pnl, 2),
                pnl_percent=round(t.pnl_percent, 2),
                strategy_type=t.strategy_type,
                ticker=t.ticker
            )
            for t in simulator.trades
        ]

        # Convert equity curve
        equity_curve = [
            EquityPoint(
                date=point['date'],
                equity=round(point['equity'], 2),
                open_positions=point['open_positions']
            )
            for point in metrics.equity_curve
        ]

        # Create performance response
        performance = PerformanceResponse(
            total_return=round(metrics.total_return, 2),
            total_return_percent=round(metrics.total_return_percent, 2),
            sharpe_ratio=round(metrics.sharpe_ratio, 2),
            max_drawdown=round(metrics.max_drawdown, 2),
            max_drawdown_percent=round(metrics.max_drawdown_percent, 2),
            win_rate=round(metrics.win_rate, 2),
            profit_factor=round(metrics.profit_factor, 2),
            total_trades=metrics.total_trades,
            winning_trades=metrics.winning_trades,
            losing_trades=metrics.losing_trades,
            average_win=round(metrics.average_win, 2),
            average_loss=round(metrics.average_loss, 2),
            largest_win=round(metrics.largest_win, 2),
            largest_loss=round(metrics.largest_loss, 2),
            avg_trade_duration_days=round(metrics.avg_trade_duration_days, 1),
            initial_capital=metrics.initial_capital,
            final_capital=round(metrics.final_capital, 2)
        )

        # Generate summary
        summary = _generate_summary(performance, request.strategy_type, request.ticker)

        return BacktestResponse(
            ticker=request.ticker,
            strategy_type=request.strategy_type,
            start_date=request.start_date,
            end_date=request.end_date,
            performance=performance,
            equity_curve=equity_curve,
            trades=trades_response,
            summary=summary
        )

    except ValueError as e:
        raise HTTPException(400, f"Invalid input: {str(e)}")
    except Exception as e:
        raise HTTPException(500, f"Backtest failed: {str(e)}")


@app.get("/api/v1/strategies")
async def list_strategies():
    """List available backtest strategies"""
    return {
        "strategies": [
            {
                "id": "iron_condor",
                "name": "Iron Condor",
                "description": "Sell iron condor monthly, hold 45 days or to profit targets",
                "risk_level": "medium",
                "typical_hold_period": "45 days"
            },
            {
                "id": "calendar_spread",
                "name": "Calendar Spread",
                "description": "Time decay strategy with front/back month spreads",
                "risk_level": "low",
                "typical_hold_period": "30 days"
            }
        ]
    }


def _generate_historical_data(
    ticker: str,
    start_date: datetime,
    end_date: datetime,
    avg_volatility: float
) -> tuple:
    """
    Generate synthetic historical price data

    Uses geometric Brownian motion to simulate realistic price movements
    """
    # Set initial price based on ticker
    price_map = {
        "SPY": 450.0,
        "QQQ": 380.0,
        "IWM": 200.0,
        "DIA": 350.0
    }
    initial_price = price_map.get(ticker, 100.0)

    # Generate daily timestamps
    current = start_date
    days_list = []
    while current <= end_date:
        # Only include weekdays
        if current.weekday() < 5:
            days_list.append(current)
        current += timedelta(days=1)

    num_days = len(days_list)

    # Generate price path using geometric Brownian motion
    np.random.seed(42)  # For reproducibility

    # Parameters
    mu = 0.10 / 252  # 10% annual drift, daily
    sigma = avg_volatility / np.sqrt(252)  # Daily volatility

    # Generate returns
    returns = np.random.normal(mu, sigma, num_days)

    # Calculate prices
    price_path = initial_price * np.exp(np.cumsum(returns))
    spot_prices = price_path.tolist()

    # Generate varying volatility (mean reversion around avg)
    vol_returns = np.random.normal(0, 0.01, num_days)
    vol_path = avg_volatility + np.cumsum(vol_returns)
    vol_path = np.clip(vol_path, 0.08, 0.50)  # Keep reasonable bounds
    volatilities = vol_path.tolist()

    return days_list, spot_prices, volatilities


def _generate_summary(
    performance: PerformanceResponse,
    strategy_type: str,
    ticker: str
) -> str:
    """Generate human-readable performance summary"""
    strategy_name = "Iron Condor" if strategy_type == "iron_condor" else "Calendar Spread"

    parts = [
        f"{strategy_name} strategy on {ticker} generated a "
        f"{performance.total_return_percent:.1f}% return "
        f"(${performance.total_return:,.0f}) over {performance.total_trades} trades."
    ]

    if performance.win_rate > 60:
        parts.append(f"Strong {performance.win_rate:.0f}% win rate with consistent profits.")
    elif performance.win_rate > 40:
        parts.append(f"Moderate {performance.win_rate:.0f}% win rate with controlled risk.")
    else:
        parts.append(f"Low {performance.win_rate:.0f}% win rate - strategy may need adjustment.")

    if performance.sharpe_ratio > 1.5:
        parts.append(f"Excellent risk-adjusted returns (Sharpe: {performance.sharpe_ratio:.2f}).")
    elif performance.sharpe_ratio > 0.5:
        parts.append(f"Good risk-adjusted returns (Sharpe: {performance.sharpe_ratio:.2f}).")
    else:
        parts.append(f"Poor risk-adjusted returns (Sharpe: {performance.sharpe_ratio:.2f}).")

    parts.append(f"Max drawdown: {performance.max_drawdown_percent:.1f}%.")

    return " ".join(parts)


if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Backtesting Service on port 8007")
    uvicorn.run(app, host="0.0.0.0", port=8007)
