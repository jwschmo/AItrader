"""
Macro & Volatility Regime Engine Service

Analyzes VIX complex (^VIX, ^VVIX, ^VIX9D, ^VIX3M) and classifies market volatility regime.
"""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import AsyncGenerator, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sqlalchemy import select, text

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from shared.config import settings
from shared.models import HealthCheckResponse
from shared.models.market_data import VIXComplexData, VolatilityRegime
from shared.utils import get_timescale_session, init_timescaledb

from analyzers import RegimeType, TermStructure, VIXAnalyzer


class RegimeResponse(BaseModel):
    """Current volatility regime response."""

    regime: str
    regime_score: float
    vix: float
    vvix: Optional[float]
    vix9d: Optional[float]
    vix3m: Optional[float]
    term_structure: str
    term_spread: Optional[float]
    vrp: Optional[float]
    spy_realized_vol: Optional[float]
    vix_change_1d: Optional[float]
    vix_change_5d: Optional[float]
    vix_change_20d: Optional[float]
    timestamp: datetime
    trading_signal: dict


class VIXHistoryResponse(BaseModel):
    """VIX complex history response."""

    count: int
    start_date: datetime
    end_date: datetime
    data: List[dict]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    """
    print(f"🚀 Starting Macro Engine Service on port {settings.macro_engine_port}")

    # Initialize database
    await init_timescaledb()

    yield

    print("🛑 Shutting down Macro Engine Service")


app = FastAPI(
    title="HedgeFundFlow - Macro Engine",
    description="Volatility regime analysis and VIX complex monitoring",
    version="0.1.0",
    lifespan=lifespan,
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthCheckResponse)
async def health_check() -> HealthCheckResponse:
    """
    Health check endpoint.
    """
    # Check database connectivity
    try:
        async with get_timescale_session() as session:
            await session.execute(text("SELECT 1"))
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return HealthCheckResponse(
        status="healthy" if db_status == "connected" else "unhealthy",
        service="macro-engine",
        version="0.1.0",
        dependencies={
            "timescaledb": db_status,
            "redis": "connected",  # TODO: Real health check
        },
    )


@app.get("/")
async def root() -> dict:
    """
    Root endpoint.
    """
    return {
        "service": "Macro Engine",
        "version": "0.1.0",
        "description": "Volatility regime classification and VIX analysis",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "regime": "/api/v1/regime/current",
            "regime_history": "/api/v1/regime/history",
            "vix_current": "/api/v1/vix/current",
            "vix_history": "/api/v1/vix/history",
            "analyze": "/api/v1/analyze",
        },
    }


@app.get("/api/v1/regime/current", response_model=RegimeResponse)
async def get_current_regime() -> RegimeResponse:
    """
    Get current volatility regime classification.

    Returns:
        Current regime analysis
    """
    async with get_timescale_session() as session:
        # Get latest regime
        stmt = select(VolatilityRegime).order_by(VolatilityRegime.timestamp.desc()).limit(1)
        result = await session.execute(stmt)
        regime = result.scalar_one_or_none()

        if not regime:
            raise HTTPException(status_code=404, detail="No regime data available")

        # Generate trading signal
        analyzer = VIXAnalyzer()

        # Create a minimal VIXAnalysis object for signal generation
        from analyzers import VIXAnalysis

        analysis = VIXAnalysis(
            vix=regime.vix,
            vvix=regime.vvix,
            vix9d=regime.vix9d,
            vix3m=regime.vix3m,
            spy_realized_vol=regime.spy_realized_vol,
            regime=RegimeType(regime.regime),
            regime_score=regime.regime_score,
            term_structure=TermStructure(regime.term_structure),
            term_spread=regime.term_spread,
            vrp=regime.vrp,
            vix_vvix_ratio=None,
            vix_change_1d=regime.vix_change_1d,
            vix_change_5d=regime.vix_change_5d,
            vix_change_20d=regime.vix_change_20d,
            timestamp=regime.timestamp,
            confidence=1.0,
        )

        trading_signal = analyzer.get_trading_signal(analysis)

        return RegimeResponse(
            regime=regime.regime,
            regime_score=regime.regime_score,
            vix=regime.vix,
            vvix=regime.vvix,
            vix9d=regime.vix9d,
            vix3m=regime.vix3m,
            term_structure=regime.term_structure,
            term_spread=regime.term_spread,
            vrp=regime.vrp,
            spy_realized_vol=regime.spy_realized_vol,
            vix_change_1d=regime.vix_change_1d,
            vix_change_5d=regime.vix_change_5d,
            vix_change_20d=regime.vix_change_20d,
            timestamp=regime.timestamp,
            trading_signal=trading_signal,
        )


@app.get("/api/v1/regime/history")
async def get_regime_history(
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    limit: int = Query(100, ge=1, le=1000, description="Max records"),
) -> dict:
    """
    Get historical regime classifications.

    Args:
        start_date: Start date (optional)
        end_date: End date (optional)
        limit: Maximum records to return

    Returns:
        Historical regime data
    """
    # Default date range
    end_date = end_date or datetime.now()
    start_date = start_date or (end_date - timedelta(days=90))

    async with get_timescale_session() as session:
        stmt = (
            select(VolatilityRegime)
            .where(VolatilityRegime.timestamp >= start_date)
            .where(VolatilityRegime.timestamp <= end_date)
            .order_by(VolatilityRegime.timestamp.desc())
            .limit(limit)
        )

        result = await session.execute(stmt)
        regimes = result.scalars().all()

        return {
            "count": len(regimes),
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "regimes": [
                {
                    "timestamp": r.timestamp.isoformat(),
                    "regime": r.regime,
                    "regime_score": r.regime_score,
                    "vix": r.vix,
                    "term_structure": r.term_structure,
                    "vrp": r.vrp,
                }
                for r in reversed(regimes)  # Oldest first
            ],
        }


@app.get("/api/v1/vix/current")
async def get_current_vix() -> dict:
    """
    Get current VIX complex data.

    Returns:
        Latest VIX complex values
    """
    async with get_timescale_session() as session:
        stmt = select(VIXComplexData).order_by(VIXComplexData.timestamp.desc()).limit(1)
        result = await session.execute(stmt)
        vix_data = result.scalar_one_or_none()

        if not vix_data:
            raise HTTPException(status_code=404, detail="No VIX data available")

        return {
            "timestamp": vix_data.timestamp.isoformat(),
            "vix": vix_data.vix,
            "vvix": vix_data.vvix,
            "vix9d": vix_data.vix9d,
            "vix3m": vix_data.vix3m,
            "vix6m": vix_data.vix6m,
            "spy_close": vix_data.spy_close,
            "spy_realized_vol": vix_data.spy_realized_vol,
            "term_structure": vix_data.term_structure,
            "vrp": vix_data.vrp,
            "vix_vvix_ratio": vix_data.vix_vvix_ratio,
        }


@app.get("/api/v1/vix/history", response_model=VIXHistoryResponse)
async def get_vix_history(
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    limit: int = Query(100, ge=1, le=1000, description="Max records"),
) -> VIXHistoryResponse:
    """
    Get historical VIX complex data.

    Args:
        start_date: Start date
        end_date: End date
        limit: Maximum records

    Returns:
        Historical VIX data
    """
    # Default date range
    end_date = end_date or datetime.now()
    start_date = start_date or (end_date - timedelta(days=90))

    async with get_timescale_session() as session:
        stmt = (
            select(VIXComplexData)
            .where(VIXComplexData.timestamp >= start_date)
            .where(VIXComplexData.timestamp <= end_date)
            .order_by(VIXComplexData.timestamp.desc())
            .limit(limit)
        )

        result = await session.execute(stmt)
        vix_data = result.scalars().all()

        return VIXHistoryResponse(
            count=len(vix_data),
            start_date=start_date,
            end_date=end_date,
            data=[
                {
                    "timestamp": v.timestamp.isoformat(),
                    "vix": v.vix,
                    "vvix": v.vvix,
                    "vix3m": v.vix3m,
                    "term_structure": v.term_structure,
                    "vrp": v.vrp,
                }
                for v in reversed(vix_data)  # Oldest first
            ],
        )


@app.post("/api/v1/analyze")
async def analyze_vix(
    vix: float,
    vvix: Optional[float] = None,
    vix3m: Optional[float] = None,
    spy_realized_vol: Optional[float] = None,
) -> dict:
    """
    Perform real-time VIX analysis with custom values.

    Args:
        vix: VIX value
        vvix: VVIX value (optional)
        vix3m: VIX3M value (optional)
        spy_realized_vol: Realized volatility (optional)

    Returns:
        Analysis result
    """
    analyzer = VIXAnalyzer()

    # Get historical VIX for context
    async with get_timescale_session() as session:
        hist_start = datetime.utcnow() - timedelta(days=30)
        stmt = (
            select(VIXComplexData.vix)
            .where(VIXComplexData.timestamp >= hist_start)
            .order_by(VIXComplexData.timestamp.desc())
        )
        result = await session.execute(stmt)
        vix_history = [row[0] for row in result.fetchall() if row[0]]

    analysis = analyzer.analyze(
        vix=vix,
        vvix=vvix,
        vix9d=None,
        vix3m=vix3m,
        spy_realized_vol=spy_realized_vol,
        vix_history=vix_history,
    )

    trading_signal = analyzer.get_trading_signal(analysis)

    return {
        "regime": analysis.regime.value,
        "regime_score": analysis.regime_score,
        "term_structure": analysis.term_structure.value,
        "vrp": analysis.vrp,
        "confidence": analysis.confidence,
        "trading_signal": trading_signal,
    }


@app.post("/api/v1/regime/calculate")
async def calculate_regime() -> dict:
    """
    Calculate and save current volatility regime from latest VIX data.

    Returns:
        Calculation result with regime classification
    """
    async with get_timescale_session() as session:
        # Get latest VIX complex data
        stmt = select(VIXComplexData).order_by(VIXComplexData.timestamp.desc()).limit(1)
        result = await session.execute(stmt)
        latest_vix = result.scalar_one_or_none()

        if not latest_vix:
            raise HTTPException(
                status_code=404,
                detail="No VIX data available. Please ingest VIX data first."
            )

        # Get historical VIX for change calculations
        hist_start = datetime.utcnow() - timedelta(days=30)
        hist_stmt = (
            select(VIXComplexData.vix)
            .where(VIXComplexData.timestamp >= hist_start)
            .order_by(VIXComplexData.timestamp.desc())
        )
        hist_result = await session.execute(hist_stmt)
        vix_history = [row[0] for row in hist_result.fetchall() if row[0]]

        # Perform analysis
        analyzer = VIXAnalyzer()
        analysis = analyzer.analyze(
            vix=latest_vix.vix,
            vvix=latest_vix.vvix,
            vix9d=latest_vix.vix9d,
            vix3m=latest_vix.vix3m,
            spy_realized_vol=latest_vix.spy_realized_vol,
            vix_history=vix_history,
        )

        # Store regime classification
        regime = VolatilityRegime(
            timestamp=analysis.timestamp,
            regime=analysis.regime.value,
            regime_score=analysis.regime_score,
            vix=analysis.vix,
            vvix=analysis.vvix or 0,
            vix9d=analysis.vix9d,
            vix3m=analysis.vix3m,
            term_structure=analysis.term_structure.value,
            term_spread=analysis.term_spread,
            vrp=analysis.vrp,
            spy_realized_vol=analysis.spy_realized_vol,
            vix_change_1d=analysis.vix_change_1d,
            vix_change_5d=analysis.vix_change_5d,
            vix_change_20d=analysis.vix_change_20d,
        )

        session.add(regime)
        await session.commit()

        # Generate trading signal
        signal = analyzer.get_trading_signal(analysis)

        return {
            "status": "success",
            "regime": analysis.regime.value,
            "regime_score": analysis.regime_score,
            "vix": analysis.vix,
            "term_structure": analysis.term_structure.value,
            "trading_signal": signal,
            "timestamp": analysis.timestamp.isoformat(),
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.macro_engine_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
