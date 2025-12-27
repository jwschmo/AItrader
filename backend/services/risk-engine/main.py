"""
Risk Engine Service

Portfolio risk monitoring, VaR calculation, correlation analysis, and compliance checks.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from shared.config import settings
from shared.models import HealthCheckResponse

from calculators.var import VaRCalculator, ExposureCalculator, Position, VaRResult


class PositionInput(BaseModel):
    """Position input model"""
    ticker: str
    quantity: int
    current_price: float
    delta: float = 1.0
    gamma: float = 0.0
    vega: float = 0.0
    theta: float = 0.0


class VaRRequest(BaseModel):
    """VaR calculation request"""
    positions: List[PositionInput]
    portfolio_volatility: float = 0.15
    historical_returns: Optional[List[float]] = None


class VaRResponse(BaseModel):
    """VaR calculation response"""
    var_1day_95: float
    var_1day_99: float
    var_10day_95: float
    var_10day_99: float
    expected_shortfall_95: float
    portfolio_value: float
    method: str


class ExposureResponse(BaseModel):
    """Portfolio exposure response"""
    total_delta: float
    total_gamma: float
    total_vega: float
    total_theta: float
    portfolio_value: float
    delta_percent: float


class ComplianceCheck(BaseModel):
    """Compliance check result"""
    check_name: str
    passed: bool
    current_value: float
    limit: float
    severity: str  # "info", "warning", "critical"
    message: str


class ComplianceResponse(BaseModel):
    """Compliance check response"""
    overall_status: str  # "compliant", "warning", "violation"
    checks: List[ComplianceCheck]
    timestamp: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    """
    print(f"🚀 Starting Risk Engine Service on port {settings.risk_engine_port}")

    yield

    print("🛑 Shutting down Risk Engine Service")


app = FastAPI(
    title="HedgeFundFlow - Risk Engine",
    description="Portfolio risk management and compliance monitoring",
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
        service="risk-engine",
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
        "service": "Risk Engine",
        "version": "0.1.0",
        "description": "Portfolio risk management and compliance",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "var": "/api/v1/risk/var",
            "exposure": "/api/v1/risk/exposure",
            "compliance": "/api/v1/compliance",
            "limits": "/api/v1/limits",
        },
    }


@app.post("/api/v1/risk/var", response_model=VaRResponse)
async def calculate_var(request: VaRRequest) -> VaRResponse:
    """
    Calculate Value at Risk for portfolio.

    Calculates VaR at multiple confidence levels and time horizons.

    Args:
        request: Portfolio positions and parameters

    Returns:
        VaR metrics including Expected Shortfall
    """
    calculator = VaRCalculator()

    # Convert input positions to internal format
    positions = [
        Position(
            ticker=p.ticker,
            quantity=p.quantity,
            current_price=p.current_price,
            delta=p.delta,
            gamma=p.gamma,
            vega=p.vega,
            theta=p.theta,
        )
        for p in request.positions
    ]

    result = calculator.calculate_portfolio_var(
        positions=positions,
        portfolio_volatility=request.portfolio_volatility,
        historical_returns=request.historical_returns,
    )

    return VaRResponse(
        var_1day_95=result.var_1day_95,
        var_1day_99=result.var_1day_99,
        var_10day_95=result.var_10day_95,
        var_10day_99=result.var_10day_99,
        expected_shortfall_95=result.expected_shortfall_95,
        portfolio_value=result.portfolio_value,
        method=result.method,
    )


@app.post("/api/v1/risk/exposure", response_model=ExposureResponse)
async def calculate_exposure(request: VaRRequest) -> ExposureResponse:
    """
    Calculate portfolio Greeks exposure.

    Args:
        request: Portfolio positions

    Returns:
        Total portfolio Greeks (delta, gamma, vega, theta)
    """
    calculator = ExposureCalculator()

    # Convert input positions
    positions = [
        Position(
            ticker=p.ticker,
            quantity=p.quantity,
            current_price=p.current_price,
            delta=p.delta,
            gamma=p.gamma,
            vega=p.vega,
            theta=p.theta,
        )
        for p in request.positions
    ]

    greeks = calculator.calculate_portfolio_greeks(positions)

    return ExposureResponse(
        total_delta=greeks["total_delta"],
        total_gamma=greeks["total_gamma"],
        total_vega=greeks["total_vega"],
        total_theta=greeks["total_theta"],
        portfolio_value=greeks["portfolio_value"],
        delta_percent=greeks["delta_percent"],
    )


@app.post("/api/v1/compliance", response_model=ComplianceResponse)
async def check_compliance(request: VaRRequest) -> ComplianceResponse:
    """
    Check portfolio compliance with risk limits.

    Args:
        request: Portfolio positions

    Returns:
        Compliance check results
    """
    from datetime import datetime

    calculator = VaRCalculator()
    exposure_calc = ExposureCalculator()

    # Convert positions
    positions = [
        Position(
            ticker=p.ticker,
            quantity=p.quantity,
            current_price=p.current_price,
            delta=p.delta,
            gamma=p.gamma,
            vega=p.vega,
            theta=p.theta,
        )
        for p in request.positions
    ]

    # Calculate metrics
    var_result = calculator.calculate_portfolio_var(
        positions, request.portfolio_volatility
    )
    greeks = exposure_calc.calculate_portfolio_greeks(positions)

    # Define limits
    PORTFOLIO_VALUE_LIMIT = 1000000  # $1M
    VAR_1DAY_95_LIMIT = 50000  # $50K
    DELTA_LIMIT = 500000  # $500K
    VEGA_LIMIT = 10000  # $10K per 1% vol change

    checks = []

    # Portfolio value check
    pv_check = ComplianceCheck(
        check_name="Portfolio Value",
        passed=var_result.portfolio_value <= PORTFOLIO_VALUE_LIMIT,
        current_value=var_result.portfolio_value,
        limit=PORTFOLIO_VALUE_LIMIT,
        severity="info" if var_result.portfolio_value <= PORTFOLIO_VALUE_LIMIT else "warning",
        message=f"Portfolio value: ${var_result.portfolio_value:,.2f} (limit: ${PORTFOLIO_VALUE_LIMIT:,.2f})",
    )
    checks.append(pv_check)

    # VaR limit check
    var_check = ComplianceCheck(
        check_name="1-Day VaR (95%)",
        passed=var_result.var_1day_95 <= VAR_1DAY_95_LIMIT,
        current_value=var_result.var_1day_95,
        limit=VAR_1DAY_95_LIMIT,
        severity="info" if var_result.var_1day_95 <= VAR_1DAY_95_LIMIT else "critical",
        message=f"VaR: ${var_result.var_1day_95:,.2f} (limit: ${VAR_1DAY_95_LIMIT:,.2f})",
    )
    checks.append(var_check)

    # Delta exposure check
    abs_delta = abs(greeks["total_delta"])
    delta_check = ComplianceCheck(
        check_name="Delta Exposure",
        passed=abs_delta <= DELTA_LIMIT,
        current_value=abs_delta,
        limit=DELTA_LIMIT,
        severity="info" if abs_delta <= DELTA_LIMIT else "warning",
        message=f"Delta exposure: ${abs_delta:,.2f} (limit: ${DELTA_LIMIT:,.2f})",
    )
    checks.append(delta_check)

    # Vega exposure check
    abs_vega = abs(greeks["total_vega"])
    vega_check = ComplianceCheck(
        check_name="Vega Exposure",
        passed=abs_vega <= VEGA_LIMIT,
        current_value=abs_vega,
        limit=VEGA_LIMIT,
        severity="info" if abs_vega <= VEGA_LIMIT else "warning",
        message=f"Vega exposure: ${abs_vega:,.2f} per 1% vol (limit: ${VEGA_LIMIT:,.2f})",
    )
    checks.append(vega_check)

    # Determine overall status
    has_critical = any(c.severity == "critical" and not c.passed for c in checks)
    has_warning = any(c.severity == "warning" and not c.passed for c in checks)

    if has_critical:
        overall_status = "violation"
    elif has_warning:
        overall_status = "warning"
    else:
        overall_status = "compliant"

    return ComplianceResponse(
        overall_status=overall_status,
        checks=checks,
        timestamp=datetime.utcnow().isoformat(),
    )


@app.get("/api/v1/limits")
async def get_risk_limits() -> dict:
    """
    Get current risk limits configuration.

    Returns:
        Dictionary of risk limits
    """
    return {
        "limits": {
            "portfolio_value": {
                "limit": 1000000,
                "description": "Maximum portfolio value",
                "unit": "USD",
            },
            "var_1day_95": {
                "limit": 50000,
                "description": "Maximum 1-day VaR at 95% confidence",
                "unit": "USD",
            },
            "delta_exposure": {
                "limit": 500000,
                "description": "Maximum absolute delta exposure",
                "unit": "USD",
            },
            "vega_exposure": {
                "limit": 10000,
                "description": "Maximum vega exposure per 1% vol change",
                "unit": "USD",
            },
        }
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.risk_engine_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
