"""
Celery tasks for data ingestion.
"""
import uuid
from datetime import datetime, timedelta
from typing import List

from shared.celery_app import celery_app
from shared.config import settings
from shared.utils import get_timescale_session

from .fetchers import PolygonFetcher, YFinanceFetcher
from .repositories.market_data_repo import MarketDataRepository


# Default tickers to fetch
DEFAULT_TICKERS = [
    "SPY",  # S&P 500 ETF
    "QQQ",  # Nasdaq ETF
    "IWM",  # Russell 2000 ETF
    # 11 SPDR Sector ETFs
    "XLK",  # Technology
    "XLF",  # Financials
    "XLV",  # Healthcare
    "XLE",  # Energy
    "XLI",  # Industrials
    "XLY",  # Consumer Discretionary
    "XLP",  # Consumer Staples
    "XLU",  # Utilities
    "XLB",  # Materials
    "XLRE",  # Real Estate
    "XLC",  # Communications
]


@celery_app.task(name="services.data-ingestion.tasks.fetch_vix_complex_task")
async def fetch_vix_complex_task() -> dict:
    """
    Fetch and store VIX complex data.

    Returns:
        Task result dictionary
    """
    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        # Create ingestion log
        await repo.create_ingestion_log(
            {
                "job_id": job_id,
                "job_type": "vix_complex",
                "status": "started",
                "source": "yfinance",
                "started_at": started_at,
            }
        )

        try:
            # Fetch VIX complex data using YFinance (free)
            fetcher = YFinanceFetcher()
            vix_data = await fetcher.fetch_vix_complex()

            # Calculate derived metrics
            if vix_data.get("vix") and vix_data.get("vix3m"):
                # Term structure
                if vix_data["vix3m"] > vix_data["vix"]:
                    vix_data["term_structure"] = "Contango"
                else:
                    vix_data["term_structure"] = "Backwardation"

            # VRP (Volatility Risk Premium)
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

            # Update log
            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            await repo.update_ingestion_log(
                job_id,
                {
                    "status": "completed",
                    "records_fetched": 1,
                    "records_inserted": 1,
                    "completed_at": completed_at,
                    "duration_seconds": duration,
                },
            )

            return {
                "job_id": job_id,
                "status": "completed",
                "vix_data": vix_data,
                "duration": duration,
            }

        except Exception as e:
            # Update log with error
            await repo.update_ingestion_log(
                job_id,
                {
                    "status": "failed",
                    "error_message": str(e)[:1000],
                    "completed_at": datetime.utcnow(),
                },
            )

            raise


@celery_app.task(name="services.data-ingestion.tasks.fetch_daily_prices_task")
async def fetch_daily_prices_task(tickers: List[str] = None) -> dict:
    """
    Fetch daily prices for specified tickers.

    Args:
        tickers: List of ticker symbols (defaults to DEFAULT_TICKERS)

    Returns:
        Task result dictionary
    """
    if tickers is None:
        tickers = DEFAULT_TICKERS

    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    # Date range: fetch last 5 days to ensure we have latest data
    end_date = datetime.now()
    start_date = end_date - timedelta(days=5)

    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        # Create ingestion log
        await repo.create_ingestion_log(
            {
                "job_id": job_id,
                "job_type": "daily_prices",
                "status": "started",
                "source": "yfinance",
                "tickers": ",".join(tickers),
                "started_at": started_at,
            }
        )

        try:
            # Use YFinance for free tier
            fetcher = YFinanceFetcher()

            total_fetched = 0
            total_inserted = 0

            for ticker in tickers:
                # Fetch data
                prices = await fetcher.fetch_daily_prices(ticker, start_date, end_date)

                if prices:
                    # Convert to dicts for database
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

                    # Upsert to database
                    inserted = await repo.upsert_price_data(price_dicts)

                    total_fetched += len(prices)
                    total_inserted += inserted

            # Update log
            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            await repo.update_ingestion_log(
                job_id,
                {
                    "status": "completed",
                    "records_fetched": total_fetched,
                    "records_inserted": total_inserted,
                    "completed_at": completed_at,
                    "duration_seconds": duration,
                },
            )

            return {
                "job_id": job_id,
                "status": "completed",
                "tickers_processed": len(tickers),
                "records_fetched": total_fetched,
                "records_inserted": total_inserted,
                "duration": duration,
            }

        except Exception as e:
            # Update log with error
            await repo.update_ingestion_log(
                job_id,
                {
                    "status": "failed",
                    "error_message": str(e)[:1000],
                    "completed_at": datetime.utcnow(),
                },
            )

            raise


@celery_app.task(name="services.data-ingestion.tasks.backfill_historical_data_task")
async def backfill_historical_data_task(days: int = 30) -> dict:
    """
    Backfill historical data for all tickers.

    Args:
        days: Number of days to backfill

    Returns:
        Task result dictionary
    """
    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    end_date = datetime.now()
    start_date = end_date - timedelta(days=days)

    async with get_timescale_session() as session:
        repo = MarketDataRepository(session)

        await repo.create_ingestion_log(
            {
                "job_id": job_id,
                "job_type": "backfill",
                "status": "started",
                "source": "yfinance",
                "tickers": ",".join(DEFAULT_TICKERS),
                "started_at": started_at,
            }
        )

        try:
            fetcher = YFinanceFetcher()

            total_fetched = 0
            total_inserted = 0

            for ticker in DEFAULT_TICKERS:
                prices = await fetcher.fetch_daily_prices(ticker, start_date, end_date)

                if prices:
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

                    inserted = await repo.upsert_price_data(price_dicts)
                    total_fetched += len(prices)
                    total_inserted += inserted

            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            await repo.update_ingestion_log(
                job_id,
                {
                    "status": "completed",
                    "records_fetched": total_fetched,
                    "records_inserted": total_inserted,
                    "completed_at": completed_at,
                    "duration_seconds": duration,
                },
            )

            return {
                "job_id": job_id,
                "status": "completed",
                "days_backfilled": days,
                "records_fetched": total_fetched,
                "records_inserted": total_inserted,
                "duration": duration,
            }

        except Exception as e:
            await repo.update_ingestion_log(
                job_id,
                {
                    "status": "failed",
                    "error_message": str(e)[:1000],
                    "completed_at": datetime.utcnow(),
                },
            )

            raise
