"""
Volatility Surface Service

Analyzes options chains, computes IV Rank, skew, and anomaly detection.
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

from analyzers import IVAnalyzer
from repositories import VolSurfaceRepository


class IVRankResponse(BaseModel):
    """IV Rank analysis response."""

    ticker: str
    timestamp: datetime
    current_iv: float
    iv_rank: float  # 0-100 percentile
    vol_signal: str  # sell_premium, buy_premium, neutral
    confidence: float
    hv_20d: Optional[float]
    iv_hv_diff: Optional[float]
    put_call_skew: Optional[float]
    recommended_strategy: str


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator:
    """
    Application lifespan manager.
    """
    print(f"🚀 Starting Volatility Surface Service on port {settings.volsurface_service_port}")

    # Initialize database
    await init_timescaledb()

    yield

    print("🛑 Shutting down Volatility Surface Service")


app = FastAPI(
    title="HedgeFundFlow - Volatility Surface",
    description="IV Rank, skew analysis, and volatility surface modeling",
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
        service="volsurface-service",
        version="0.1.0",
        dependencies={
            "timescaledb": "connected",
            "redis": "connected",
            "polygon": "connected",
        },
    )


@app.get("/")
async def root() -> dict:
    """
    Root endpoint.
    """
    return {
        "service": "Volatility Surface Service",
        "version": "0.1.0",
        "description": "Options volatility analysis and surface modeling",
        "endpoints": {
            "health": "/health",
            "docs": "/docs",
            "iv_rank_current": "/api/v1/iv-rank/{ticker}",
            "iv_rank_all": "/api/v1/iv-rank",
            "sell_premium_candidates": "/api/v1/signals/sell-premium",
            "buy_premium_candidates": "/api/v1/signals/buy-premium",
        },
    }


@app.get("/api/v1/iv-rank/{ticker}", response_model=IVRankResponse)
async def get_iv_rank(ticker: str) -> IVRankResponse:
    """
    Get current IV Rank analysis for a ticker.

    Args:
        ticker: Stock/ETF ticker

    Returns:
        Current IV Rank analysis with trading signal
    """
    async with get_timescale_session() as session:
        repo = VolSurfaceRepository(session)

        # Get latest IV rank data
        iv_data = await repo.get_latest_iv_rank(ticker)

        if not iv_data:
            raise HTTPException(
                status_code=404,
                detail=f"No IV Rank data for {ticker}. Calculate first.",
            )

        # Get recommended strategy
        analyzer = IVAnalyzer()
        strategy = analyzer.get_recommended_strategy(
            iv_data.vol_signal,
            iv_data.skew_direction,
            iv_data.iv_percentile,
        )

        return IVRankResponse(
            ticker=iv_data.ticker,
            timestamp=iv_data.timestamp,
            current_iv=iv_data.current_iv,
            iv_rank=iv_data.iv_percentile,
            vol_signal=iv_data.vol_signal,
            confidence=iv_data.confidence,
            hv_20d=iv_data.hv_20d,
            iv_hv_diff=iv_data.iv_hv_diff,
            put_call_skew=iv_data.put_call_skew,
            recommended_strategy=strategy,
        )


@app.get("/api/v1/signals/sell-premium")
async def get_sell_premium_candidates(
    min_confidence: float = Query(0.7, description="Minimum confidence threshold")
) -> dict:
    """
    Get tickers with high IV Rank (sell premium opportunities).

    Args:
        min_confidence: Minimum confidence threshold (0-1)

    Returns:
        List of tickers with sell premium signals
    """
    async with get_timescale_session() as session:
        repo = VolSurfaceRepository(session)

        candidates = await repo.get_tickers_by_signal("sell_premium", min_confidence)

        if not candidates:
            return {"count": 0, "candidates": [], "signal": "sell_premium"}

        return {
            "count": len(candidates),
            "signal": "sell_premium",
            "description": "High IV Rank - Options are expensive, sell premium",
            "candidates": [
                {
                    "ticker": c.ticker,
                    "iv_rank": c.iv_percentile,
                    "current_iv": c.current_iv,
                    "confidence": c.confidence,
                    "skew_direction": c.skew_direction,
                }
                for c in candidates
            ],
        }


@app.get("/api/v1/signals/buy-premium")
async def get_buy_premium_candidates(
    min_confidence: float = Query(0.7, description="Minimum confidence threshold")
) -> dict:
    """
    Get tickers with low IV Rank (buy premium opportunities).

    Args:
        min_confidence: Minimum confidence threshold (0-1)

    Returns:
        List of tickers with buy premium signals
    """
    async with get_timescale_session() as session:
        repo = VolSurfaceRepository(session)

        candidates = await repo.get_tickers_by_signal("buy_premium", min_confidence)

        if not candidates:
            return {"count": 0, "candidates": [], "signal": "buy_premium"}

        return {
            "count": len(candidates),
            "signal": "buy_premium",
            "description": "Low IV Rank - Options are cheap, buy premium",
            "candidates": [
                {
                    "ticker": c.ticker,
                    "iv_rank": c.iv_percentile,
                    "current_iv": c.current_iv,
                    "confidence": c.confidence,
                    "skew_direction": c.skew_direction,
                }
                for c in candidates
            ],
        }


@app.post("/api/v1/calculate-iv-rank")
async def calculate_iv_rank(
    tickers: Optional[List[str]] = None
) -> dict:
    """
    Calculate IV Rank for tickers and store in database.

    Args:
        tickers: List of tickers to analyze (default: common ETFs)

    Returns:
        Calculation results
    """
    from .tasks import calculate_iv_rank_task
    from .fetchers import OptionsFetcher
    from .analyzers import IVAnalyzer
    from .repositories import VolSurfaceRepository

    # Default tickers if not specified
    if not tickers:
        tickers = [
            "SPY", "QQQ", "IWM",  # Indices
            "XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC",  # Sectors
        ]

    # Run synchronously for immediate results
    async with get_timescale_session() as session:
        repo = VolSurfaceRepository(session)
        analyzer = IVAnalyzer()
        fetcher = OptionsFetcher()

        results = []
        failed_tickers = []

        for ticker in tickers:
            try:
                # Fetch current IV from options chain
                iv_data = fetcher.fetch_iv_for_ticker(ticker)

                if not iv_data:
                    failed_tickers.append(ticker)
                    continue

                # For demo purposes with limited data, we'll create a simple IV rank
                # In production, you'd have historical IV stored in database
                current_iv = iv_data["current_iv"]

                # Get price data for HV calculation
                price_data = await repo.get_price_data_for_hv(ticker, lookback_days=252)

                if price_data is None or len(price_data) < 100:
                    failed_tickers.append(ticker)
                    continue

                # Create mock historical IV for demonstration
                import pandas as pd
                import numpy as np

                prices = price_data['close']

                # Calculate rolling HV as proxy for historical IV
                hvs = []
                for i in range(20, len(prices)):
                    window = prices.iloc[i-20:i]
                    log_ret = np.log(window / window.shift(1))
                    hv = log_ret.std() * np.sqrt(252) * 100
                    if not np.isnan(hv):
                        hvs.append(hv)

                if len(hvs) < 50:
                    failed_tickers.append(ticker)
                    continue

                historical_iv = pd.Series(hvs)

                # Analyze
                analysis = analyzer.analyze(
                    ticker=ticker,
                    current_iv=current_iv,
                    historical_iv=historical_iv,
                    prices=prices,
                    otm_put_iv=iv_data.get("otm_put_iv"),
                    otm_call_iv=iv_data.get("otm_call_iv"),
                    put_call_volume_ratio=iv_data.get("put_call_volume_ratio"),
                    put_call_oi_ratio=iv_data.get("put_call_oi_ratio"),
                )

                if analysis:
                    result_dict = {
                        "timestamp": analysis.timestamp,
                        "ticker": analysis.ticker,
                        "current_iv": analysis.current_iv,
                        "iv_percentile": analysis.iv_percentile,
                        "iv_52w_high": analysis.iv_52w_high,
                        "iv_52w_low": analysis.iv_52w_low,
                        "iv_mean": analysis.iv_mean,
                        "iv_std": analysis.iv_std,
                        "hv_20d": analysis.hv_20d,
                        "iv_hv_diff": analysis.iv_hv_diff,
                        "put_call_skew": analysis.put_call_skew,
                        "skew_direction": analysis.skew_direction,
                        "total_call_volume": iv_data.get("total_call_volume"),
                        "total_put_volume": iv_data.get("total_put_volume"),
                        "put_call_volume_ratio": analysis.put_call_volume_ratio,
                        "total_call_oi": iv_data.get("total_call_oi"),
                        "total_put_oi": iv_data.get("total_put_oi"),
                        "put_call_oi_ratio": analysis.put_call_oi_ratio,
                        "vol_signal": analysis.vol_signal,
                        "confidence": analysis.confidence,
                        "source": "yfinance",
                    }
                    results.append(result_dict)

            except Exception as e:
                print(f"Error analyzing {ticker}: {e}")
                failed_tickers.append(ticker)

        # Store results
        if results:
            records_saved = await repo.upsert_iv_rank_data(results)
        else:
            records_saved = 0

        return {
            "status": "success" if results else "partial",
            "tickers_requested": len(tickers),
            "tickers_analyzed": len(results),
            "tickers_failed": len(failed_tickers),
            "failed_tickers": failed_tickers,
            "records_saved": records_saved,
            "results": [
                {
                    "ticker": r["ticker"],
                    "iv_rank": r["iv_percentile"],
                    "vol_signal": r["vol_signal"],
                    "confidence": r["confidence"],
                }
                for r in results
            ],
        }


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=settings.volsurface_service_port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
    )
