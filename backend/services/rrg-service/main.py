"""
RRG (Relative Rotation Graph) Service

Computes sector rotation analysis for 11 SPDR sectors vs SPY.
"""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import AsyncGenerator, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))

from shared.config import settings
from shared.models import HealthCheckResponse
from shared.utils import get_timescale_session, init_timescaledb

from analyzers import RRGAnalyzer
from repositories import RRGRepository


class RRGAnalysisResponse(BaseModel):
    """RRG analysis response for a single sector."""

    ticker: str
    timestamp: datetime
    benchmark: str
    rs_ratio: float
    rs_momentum: float
    quadrant: str
    ticker_price: float
    benchmark_price: float
    ticker_return_13w: float
    benchmark_return_13w: float


class RRGSnapshotResponse(BaseModel):
    """RRG snapshot response with all sectors."""

    timestamp: datetime
    benchmark: str
    sectors: List[RRGAnalysisResponse]
    quadrant_counts: dict
    rotation_signal: str


class QuadrantResponse(BaseModel):
    """Sectors in a specific quadrant."""

    quadrant: str
    count: int
    sectors: List[RRGAnalysisResponse]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    """
    print(f"🚀 Starting RRG Service on port {settings.rrg_service_port}")

    # Initialize database
    await init_timescaledb()

    yield

    print("🛑 Shutting down RRG Service")


app = FastAPI(
    title="HedgeFundFlow - RRG Service",
    description="Sector rotation analysis using Relative Rotation Graphs",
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
    # Check database connectivity
    try:
        async with get_timescale_session() as session:
            await session.execute("SELECT 1")
        db_status = "connected"
    except Exception as e:
        db_status = f"error: {str(e)}"

    return HealthCheckResponse(
        status="healthy" if db_status == "connected" else "unhealthy",
        service="rrg-service",
        version="0.1.0",
        dependencies={
            "timescaledb": db_status,
            "redis": "connected",
        },
    )


@app.get("/")
async def root() -> dict:
    """
    Root endpoint.
    """
    return {
        "service": "RRG Service",
        "version": "0.1.0",
        "description": "Sector rotation and relative strength analysis",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "rrg_current": "/api/v1/rrg/current",
            "rrg_calculate": "/api/v1/rrg/calculate",
            "sectors": "/api/v1/sectors",
            "quadrant": "/api/v1/quadrant/{quadrant_name}",
            "history": "/api/v1/history/{ticker}",
        },
        "sectors_tracked": RRGAnalyzer.SECTOR_TICKERS,
    }


@app.get("/api/v1/rrg/current", response_model=RRGSnapshotResponse)
async def get_current_rrg(
    benchmark: str = Query("SPY", description="Benchmark ticker")
) -> RRGSnapshotResponse:
    """
    Get current RRG analysis for all sectors.

    Args:
        benchmark: Benchmark ticker (default: SPY)

    Returns:
        Current RRG snapshot with all sectors
    """
    async with get_timescale_session() as session:
        repo = RRGRepository(session)

        # Get latest analysis
        analyses = await repo.get_latest_rrg_analysis(benchmark=benchmark)

        if not analyses:
            raise HTTPException(
                status_code=404,
                detail="No RRG analysis available. Run /api/v1/rrg/calculate first.",
            )

        # Convert to response format
        sectors = [
            RRGAnalysisResponse(
                ticker=a.ticker,
                timestamp=a.timestamp,
                benchmark=a.benchmark,
                rs_ratio=a.rs_ratio,
                rs_momentum=a.rs_momentum,
                quadrant=a.quadrant,
                ticker_price=a.ticker_price,
                benchmark_price=a.benchmark_price,
                ticker_return_13w=a.ticker_return_13w,
                benchmark_return_13w=a.benchmark_return_13w,
            )
            for a in analyses
        ]

        # Count by quadrant
        quadrant_counts = {"Leading": 0, "Improving": 0, "Lagging": 0, "Weakening": 0}
        for sector in sectors:
            quadrant_counts[sector.quadrant] += 1

        # Get rotation signal
        snapshot = await repo.get_rrg_snapshot()
        rotation_signal = snapshot.rotation_signal if snapshot else "neutral"

        return RRGSnapshotResponse(
            timestamp=analyses[0].timestamp,
            benchmark=benchmark,
            sectors=sectors,
            quadrant_counts=quadrant_counts,
            rotation_signal=rotation_signal,
        )


@app.post("/api/v1/rrg/calculate")
async def calculate_rrg(
    benchmark: str = Query("SPY", description="Benchmark ticker"),
    lookback_days: int = Query(150, description="Days of history to use (min 85 required)"),
) -> dict:
    """
    Calculate RRG analysis for all sectors and store in database.

    Args:
        benchmark: Benchmark ticker (default: SPY)
        lookback_days: Days of historical data to fetch

    Returns:
        Calculation results
    """
    async with get_timescale_session() as session:
        repo = RRGRepository(session)
        analyzer = RRGAnalyzer(benchmark=benchmark)

        # Get price data
        all_tickers = analyzer.SECTOR_TICKERS + [benchmark]
        price_data = await repo.get_price_data_for_rrg(all_tickers, lookback_days)

        if benchmark not in price_data:
            raise HTTPException(
                status_code=400,
                detail=f"Benchmark {benchmark} data not available. Ingest data first.",
            )

        # Check which sectors have data
        available_sectors = [t for t in analyzer.SECTOR_TICKERS if t in price_data]
        if not available_sectors:
            raise HTTPException(
                status_code=400,
                detail="No sector data available. Ingest sector ETF data first.",
            )

        # Run RRG analysis
        results = analyzer.analyze_all_sectors(price_data, price_data[benchmark])

        if not results:
            raise HTTPException(
                status_code=400,
                detail="RRG calculation failed. Check if sufficient historical data exists.",
            )

        # Store results
        analyses = [
            {
                "timestamp": r.timestamp,
                "ticker": r.ticker,
                "benchmark": r.benchmark,
                "raw_rs": r.raw_rs,
                "rs_ratio": r.rs_ratio,
                "rs_momentum": r.rs_momentum,
                "quadrant": r.quadrant,
                "ticker_price": r.ticker_price,
                "benchmark_price": r.benchmark_price,
                "ticker_return_13w": r.ticker_return_13w,
                "benchmark_return_13w": r.benchmark_return_13w,
            }
            for r in results
        ]

        records_saved = await repo.upsert_rrg_analysis(analyses)

        # Generate rotation signal
        rotation_signal = analyzer.get_rotation_signal(results)

        # Create snapshot
        quadrants = {"Leading": [], "Improving": [], "Lagging": [], "Weakening": []}
        for r in results:
            quadrants[r.quadrant].append(r.ticker)

        snapshot = {
            "timestamp": results[0].timestamp,
            "benchmark": benchmark,
            "leading_count": len(quadrants["Leading"]),
            "improving_count": len(quadrants["Improving"]),
            "lagging_count": len(quadrants["Lagging"]),
            "weakening_count": len(quadrants["Weakening"]),
            "leading_sectors": ",".join(quadrants["Leading"]),
            "improving_sectors": ",".join(quadrants["Improving"]),
            "lagging_sectors": ",".join(quadrants["Lagging"]),
            "weakening_sectors": ",".join(quadrants["Weakening"]),
            "rotation_signal": rotation_signal,
        }

        await repo.upsert_rrg_snapshot(snapshot)

        return {
            "status": "success",
            "timestamp": results[0].timestamp.isoformat(),
            "sectors_analyzed": len(results),
            "records_saved": records_saved,
            "rotation_signal": rotation_signal,
            "quadrant_counts": {
                "Leading": len(quadrants["Leading"]),
                "Improving": len(quadrants["Improving"]),
                "Lagging": len(quadrants["Lagging"]),
                "Weakening": len(quadrants["Weakening"]),
            },
        }


@app.get("/api/v1/sectors")
async def get_all_sectors() -> dict:
    """
    Get list of all tracked sector ETFs.

    Returns:
        List of sector tickers with descriptions
    """
    sectors = {
        "XLK": "Technology",
        "XLF": "Financials",
        "XLV": "Healthcare",
        "XLE": "Energy",
        "XLI": "Industrials",
        "XLY": "Consumer Discretionary",
        "XLP": "Consumer Staples",
        "XLU": "Utilities",
        "XLB": "Materials",
        "XLRE": "Real Estate",
        "XLC": "Communications",
    }

    return {
        "benchmark": "SPY",
        "sectors": [{"ticker": k, "name": v} for k, v in sectors.items()],
        "total": len(sectors),
    }


@app.get("/api/v1/quadrant/{quadrant_name}", response_model=QuadrantResponse)
async def get_sectors_by_quadrant(
    quadrant_name: str,
    benchmark: str = Query("SPY", description="Benchmark ticker"),
) -> QuadrantResponse:
    """
    Get all sectors in a specific quadrant.

    Args:
        quadrant_name: Quadrant (Leading, Improving, Lagging, Weakening)
        benchmark: Benchmark ticker

    Returns:
        Sectors in the specified quadrant
    """
    valid_quadrants = ["Leading", "Improving", "Lagging", "Weakening"]
    if quadrant_name not in valid_quadrants:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid quadrant. Must be one of: {', '.join(valid_quadrants)}",
        )

    async with get_timescale_session() as session:
        repo = RRGRepository(session)
        analyses = await repo.get_sectors_by_quadrant(quadrant_name, benchmark=benchmark)

        sectors = [
            RRGAnalysisResponse(
                ticker=a.ticker,
                timestamp=a.timestamp,
                benchmark=a.benchmark,
                rs_ratio=a.rs_ratio,
                rs_momentum=a.rs_momentum,
                quadrant=a.quadrant,
                ticker_price=a.ticker_price,
                benchmark_price=a.benchmark_price,
                ticker_return_13w=a.ticker_return_13w,
                benchmark_return_13w=a.benchmark_return_13w,
            )
            for a in analyses
        ]

        return QuadrantResponse(
            quadrant=quadrant_name,
            count=len(sectors),
            sectors=sectors,
        )


@app.get("/api/v1/history/{ticker}")
async def get_rrg_history(
    ticker: str,
    days: int = Query(30, description="Days of history"),
    benchmark: str = Query("SPY", description="Benchmark ticker"),
) -> dict:
    """
    Get RRG history for a specific sector.

    Args:
        ticker: Sector ticker
        days: Days of history to retrieve
        benchmark: Benchmark ticker

    Returns:
        Historical RRG analysis
    """
    async with get_timescale_session() as session:
        repo = RRGRepository(session)

        end_date = datetime.utcnow()
        start_date = end_date - timedelta(days=days)

        history = await repo.get_rrg_history(ticker, start_date, end_date, benchmark)

        if not history:
            raise HTTPException(
                status_code=404,
                detail=f"No RRG history found for {ticker}",
            )

        return {
            "ticker": ticker,
            "benchmark": benchmark,
            "count": len(history),
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "history": [
                {
                    "timestamp": h.timestamp.isoformat(),
                    "rs_ratio": h.rs_ratio,
                    "rs_momentum": h.rs_momentum,
                    "quadrant": h.quadrant,
                    "ticker_return_13w": h.ticker_return_13w,
                }
                for h in history
            ],
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.rrg_service_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
