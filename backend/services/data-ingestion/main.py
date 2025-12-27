"""
Data Ingestion Service

Market data pipeline for fetching and storing price data, options chains, and VIX complex.
"""
from contextlib import asynccontextmanager
from datetime import datetime, timedelta
from typing import AsyncGenerator, List, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from shared.config import settings
from shared.models import HealthCheckResponse
from shared.utils import get_timescale_session

from fetchers import YFinanceFetcher
from repositories.market_data_repo import MarketDataRepository


class IngestPricesRequest(BaseModel):
    """Request model for ingesting prices."""

    tickers: List[str]
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None


class IngestResponse(BaseModel):
    """Response model for ingestion operations."""

    job_id: str
    status: str
    records_fetched: int
    records_inserted: int
    duration_seconds: float
    message: str


class VIXComplexResponse(BaseModel):
    """Response model for VIX complex data."""

    timestamp: datetime
    vix: Optional[float]
    vvix: Optional[float]
    vix9d: Optional[float]
    vix3m: Optional[float]
    vix6m: Optional[float]
    spy_close: Optional[float]
    spy_realized_vol: Optional[float]
    term_structure: Optional[str]
    vrp: Optional[float]
    vix_vvix_ratio: Optional[float]


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    """
    print(f"🚀 Starting Data Ingestion Service on port {settings.data_ingestion_port}")

    # Initialize database
    from shared.utils import init_timescaledb

    await init_timescaledb()

    yield

    print("🛑 Shutting down Data Ingestion Service")


app = FastAPI(
    title="HedgeFundFlow - Data Ingestion",
    description="Market data collection and storage pipeline",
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
        service="data-ingestion",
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
        "service": "Data Ingestion Service",
        "version": "0.1.0",
        "description": "Market data collection and ETL pipeline",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "ingest_prices": "POST /api/v1/ingest/prices",
            "ingest_vix": "POST /api/v1/ingest/vix",
            "latest_vix": "GET /api/v1/vix/latest",
            "price_history": "GET /api/v1/prices/{ticker}",
        },
    }


@app.post("/api/v1/ingest/prices", response_model=IngestResponse)
async def ingest_prices(request: IngestPricesRequest) -> IngestResponse:
    """
    Manually trigger price data ingestion for specified tickers.

    Args:
        request: Ingestion request with tickers and date range

    Returns:
        Ingestion result
    """
    import uuid

    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    # Default date range if not provided
    end_date = request.end_date or datetime.now()
    start_date = request.start_date or (end_date - timedelta(days=5))

    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        try:
            fetcher = YFinanceFetcher()

            total_fetched = 0
            total_inserted = 0

            for ticker in request.tickers:
                # Fetch data
                prices = await fetcher.fetch_daily_prices(ticker, start_date, end_date)

                if prices:
                    # Convert to dicts
                    price_dicts = [
                        {
                            "ticker": p.ticker,
                            "timestamp": p.timestamp,
                            "open": p.open,
                            "high": p.high,
                            "low": p.low,
                            "close": p.close,
                            "volume": p.volume,
                            "adjusted_close": p.adjusted_close,
                            "source": "yfinance",
                        }
                        for p in prices
                    ]

                    # Upsert
                    inserted = await repo.upsert_price_data(price_dicts)

                    total_fetched += len(prices)
                    total_inserted += inserted

            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            return IngestResponse(
                job_id=job_id,
                status="completed",
                records_fetched=total_fetched,
                records_inserted=total_inserted,
                duration_seconds=duration,
                message=f"Successfully ingested data for {len(request.tickers)} tickers",
            )

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@app.post("/api/v1/ingest/vix", response_model=VIXComplexResponse)
async def ingest_vix_complex() -> VIXComplexResponse:
    """
    Fetch and store latest VIX complex data.

    Returns:
        VIX complex data
    """
    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        try:
            # Fetch VIX complex
            fetcher = YFinanceFetcher()
            vix_data = await fetcher.fetch_vix_complex()

            # Calculate derived metrics
            if vix_data.get("vix") and vix_data.get("vix3m"):
                if vix_data["vix3m"] > vix_data["vix"]:
                    vix_data["term_structure"] = "Contango"
                else:
                    vix_data["term_structure"] = "Backwardation"

            # VRP
            if vix_data.get("vix") and vix_data.get("spy_realized_vol"):
                vix_data["vrp"] = vix_data["vix"] - vix_data["spy_realized_vol"]

            # VIX/VVIX ratio
            if vix_data.get("vix") and vix_data.get("vvix"):
                vix_data["vix_vvix_ratio"] = vix_data["vix"] / vix_data["vvix"]

            # Add metadata
            vix_data["timestamp"] = datetime.utcnow()
            vix_data["source"] = "yfinance"

            # Save to database
            await repo.upsert_vix_complex(vix_data)

            return VIXComplexResponse(**vix_data)

        except Exception as e:
            raise HTTPException(status_code=500, detail=f"VIX ingestion failed: {str(e)}")


@app.get("/api/v1/vix/latest", response_model=VIXComplexResponse)
async def get_latest_vix() -> VIXComplexResponse:
    """
    Get the most recent VIX complex data from database.

    Returns:
        Latest VIX complex data
    """
    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        vix_data = await repo.get_latest_vix_complex()

        if not vix_data:
            raise HTTPException(status_code=404, detail="No VIX data found")

        return VIXComplexResponse(
            timestamp=vix_data.timestamp,
            vix=vix_data.vix,
            vvix=vix_data.vvix,
            vix9d=vix_data.vix9d,
            vix3m=vix_data.vix3m,
            vix6m=vix_data.vix6m,
            spy_close=vix_data.spy_close,
            spy_realized_vol=vix_data.spy_realized_vol,
            term_structure=vix_data.term_structure,
            vrp=vix_data.vrp,
            vix_vvix_ratio=vix_data.vix_vvix_ratio,
        )


@app.get("/api/v1/prices/{ticker}")
async def get_price_history(
    ticker: str,
    start_date: Optional[datetime] = Query(None, description="Start date"),
    end_date: Optional[datetime] = Query(None, description="End date"),
    limit: int = Query(100, ge=1, le=1000, description="Max records to return"),
) -> dict:
    """
    Get price history for a ticker.

    Args:
        ticker: Stock ticker symbol
        start_date: Start date (optional)
        end_date: End date (optional)
        limit: Maximum records to return

    Returns:
        Price history
    """
    # Default date range
    end_date = end_date or datetime.now()
    start_date = start_date or (end_date - timedelta(days=365))

    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        prices = await repo.get_price_data(ticker.upper(), start_date, end_date)

        # Apply limit
        prices = prices[-limit:] if len(prices) > limit else prices

        return {
            "ticker": ticker.upper(),
            "count": len(prices),
            "start_date": start_date.isoformat(),
            "end_date": end_date.isoformat(),
            "prices": [
                {
                    "timestamp": p.timestamp.isoformat(),
                    "open": p.open,
                    "high": p.high,
                    "low": p.low,
                    "close": p.close,
                    "volume": p.volume,
                    "adjusted_close": p.adjusted_close,
                }
                for p in prices
            ],
        }


@app.get("/api/v1/status/jobs")
async def get_job_status() -> dict:
    """
    Get status of recent ingestion jobs.

    Returns:
        Recent job statuses
    """
    # TODO: Implement job status tracking
    return {
        "recent_jobs": [],
        "message": "Job tracking coming soon",
    }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.data_ingestion_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
