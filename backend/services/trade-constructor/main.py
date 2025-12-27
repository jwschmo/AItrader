"""
Trade Constructor Service

Generates trade ideas from combined signals (Iron Condors, Spreads, Calendars, etc.).
"""
from contextlib import asynccontextmanager
from datetime import datetime
from typing import AsyncGenerator, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from shared.config import settings
from shared.models import HealthCheckResponse

from strategies.builder import StrategyBuilder, OptionLeg, OptionsStrategy


class StrategyRequest(BaseModel):
    """Request for strategy suggestion"""
    ticker: str
    spot_price: float
    volatility: float
    regime: str = "Normal"
    bias: str = "neutral"


class StrategyResponse(BaseModel):
    """Strategy response"""
    strategy_type: str
    ticker: str
    legs: List[dict]
    total_delta: float
    total_gamma: float
    total_theta: float
    total_vega: float
    max_profit: float
    max_loss: float
    breakeven_points: List[float]
    net_credit: float
    confidence: float
    reasoning: List[str]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    """
    print(f"🚀 Starting Trade Constructor Service on port {settings.trade_constructor_port}")

    yield

    print("🛑 Shutting down Trade Constructor Service")


app = FastAPI(
    title="HedgeFundFlow - Trade Constructor",
    description="Automated options strategy generation and trade recommendations",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check() -> HealthCheckResponse:
    """
    Health check endpoint.
    """
    return HealthCheckResponse(
        status="healthy",
        service="trade-constructor",
        version="0.1.0",
        dependencies={
            "postgres": "connected",
            "redis": "connected",
        },
    )


@app.get("/")
async def root() -> dict:
    """
    Root endpoint.
    """
    return {
        "service": "Trade Constructor",
        "version": "0.1.0",
        "description": "Options strategy generation and trade recommendations",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "suggest": "/api/v1/trades/suggest",
            "iron_condor": "/api/v1/strategies/iron-condor",
            "calendar_spread": "/api/v1/strategies/calendar-spread",
            "butterfly": "/api/v1/strategies/butterfly",
            "strategies": "/api/v1/strategies",
        },
    }


@app.post("/api/v1/trades/suggest", response_model=StrategyResponse)
async def suggest_trade(request: StrategyRequest) -> StrategyResponse:
    """
    Suggest best options strategy based on market conditions.

    Args:
        request: Strategy request with ticker, price, volatility, regime, and bias

    Returns:
        Recommended strategy with all details
    """
    builder = StrategyBuilder()

    strategy = builder.suggest_strategy(
        ticker=request.ticker,
        spot_price=request.spot_price,
        volatility=request.volatility,
        regime=request.regime,
        bias=request.bias,
    )

    return _convert_strategy(strategy)


@app.get("/api/v1/strategies/iron-condor", response_model=StrategyResponse)
async def build_iron_condor(
    ticker: str = Query(..., description="Underlying ticker"),
    spot_price: float = Query(..., description="Current stock price"),
    volatility: float = Query(..., description="Implied volatility (e.g., 0.20 for 20%)"),
    days_to_expiry: int = Query(45, description="Days until expiration"),
    wing_width: float = Query(5.0, description="Distance from spot to short strikes"),
    spread_width: float = Query(10.0, description="Width of each vertical spread"),
) -> StrategyResponse:
    """
    Build an Iron Condor strategy.

    Good for low volatility, range-bound markets.
    Sells OTM put + call spreads to collect premium.

    Returns:
        Iron Condor strategy details
    """
    builder = StrategyBuilder()

    strategy = builder.build_iron_condor(
        ticker=ticker,
        spot_price=spot_price,
        volatility=volatility,
        days_to_expiry=days_to_expiry,
        wing_width=wing_width,
        spread_width=spread_width,
    )

    return _convert_strategy(strategy)


@app.get("/api/v1/strategies/calendar-spread", response_model=StrategyResponse)
async def build_calendar_spread(
    ticker: str = Query(..., description="Underlying ticker"),
    spot_price: float = Query(..., description="Current stock price"),
    volatility: float = Query(..., description="Implied volatility"),
    near_dte: int = Query(30, description="Days to expiry for short option"),
    far_dte: int = Query(60, description="Days to expiry for long option"),
    strike_offset: float = Query(0.0, description="Offset from ATM (0 for ATM)"),
) -> StrategyResponse:
    """
    Build a Calendar Spread (Time Spread).

    Profits from time decay and volatility expansion.
    Sells near-term option, buys far-term option.

    Returns:
        Calendar Spread strategy details
    """
    builder = StrategyBuilder()

    strategy = builder.build_calendar_spread(
        ticker=ticker,
        spot_price=spot_price,
        volatility=volatility,
        near_dte=near_dte,
        far_dte=far_dte,
        strike_offset=strike_offset,
    )

    return _convert_strategy(strategy)


@app.get("/api/v1/strategies/butterfly", response_model=StrategyResponse)
async def build_butterfly(
    ticker: str = Query(..., description="Underlying ticker"),
    spot_price: float = Query(..., description="Current stock price"),
    volatility: float = Query(..., description="Implied volatility"),
    days_to_expiry: int = Query(45, description="Days until expiration"),
    wing_width: float = Query(5.0, description="Distance between strikes"),
) -> StrategyResponse:
    """
    Build a Butterfly Spread.

    Limited risk, limited profit strategy for low volatility.
    Buy 1 ITM call, sell 2 ATM calls, buy 1 OTM call.

    Returns:
        Butterfly strategy details
    """
    builder = StrategyBuilder()

    strategy = builder.build_butterfly(
        ticker=ticker,
        spot_price=spot_price,
        volatility=volatility,
        days_to_expiry=days_to_expiry,
        wing_width=wing_width,
    )

    return _convert_strategy(strategy)


@app.get("/api/v1/strategies")
async def list_strategies() -> dict:
    """
    List all available strategy types.

    Returns:
        Dictionary of available strategies with descriptions
    """
    return {
        "strategies": [
            {
                "type": "iron_condor",
                "name": "Iron Condor",
                "description": "Sell OTM put and call spreads for premium collection",
                "best_for": "Low volatility, range-bound markets",
                "max_profit": "Net credit received",
                "max_loss": "Spread width - net credit",
                "complexity": "Intermediate",
            },
            {
                "type": "calendar_spread",
                "name": "Calendar Spread",
                "description": "Sell near-term option, buy far-term option",
                "best_for": "Expecting volatility expansion",
                "max_profit": "Varies with vol expansion",
                "max_loss": "Net debit paid",
                "complexity": "Advanced",
            },
            {
                "type": "butterfly",
                "name": "Butterfly Spread",
                "description": "Buy 1 ITM, sell 2 ATM, buy 1 OTM",
                "best_for": "Price expected to stay near ATM",
                "max_profit": "Wing width - net debit",
                "max_loss": "Net debit paid",
                "complexity": "Intermediate",
            },
        ]
    }


def _convert_strategy(strategy: OptionsStrategy) -> StrategyResponse:
    """Convert internal strategy to API response"""
    legs_data = []
    for leg in strategy.legs:
        leg_dict = {
            "option_type": leg.option_type,
            "action": leg.action,
            "strike": leg.strike,
            "quantity": leg.quantity,
            "expiry_date": leg.expiry_date.isoformat(),
            "premium": leg.premium,
        }
        if leg.greeks:
            leg_dict["greeks"] = {
                "delta": leg.greeks.delta,
                "gamma": leg.greeks.gamma,
                "theta": leg.greeks.theta,
                "vega": leg.greeks.vega,
                "rho": leg.greeks.rho,
                "price": leg.greeks.price,
            }
        legs_data.append(leg_dict)

    return StrategyResponse(
        strategy_type=strategy.strategy_type,
        ticker=strategy.ticker,
        legs=legs_data,
        total_delta=strategy.total_delta,
        total_gamma=strategy.total_gamma,
        total_theta=strategy.total_theta,
        total_vega=strategy.total_vega,
        max_profit=strategy.max_profit,
        max_loss=strategy.max_loss,
        breakeven_points=strategy.breakeven_points,
        net_credit=strategy.net_credit,
        confidence=strategy.confidence,
        reasoning=strategy.reasoning,
    )


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.trade_constructor_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
