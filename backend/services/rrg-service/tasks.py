"""
Celery tasks for RRG Service.
"""
import uuid
from datetime import datetime

from shared.celery_app import celery_app
from shared.utils import get_timescale_session

from .analyzers import RRGAnalyzer
from .repositories import RRGRepository


@celery_app.task(name="services.rrg-service.tasks.calculate_rrg_task")
async def calculate_rrg_task(
    benchmark: str = "SPY",
    lookback_days: int = 100,
) -> dict:
    """
    Calculate RRG analysis for all sectors and store in database.

    Args:
        benchmark: Benchmark ticker (default: SPY)
        lookback_days: Days of historical data to use

    Returns:
        Task result dictionary
    """
    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    async with get_timescale_session() as session:
        try:
            repo = RRGRepository(session)
            analyzer = RRGAnalyzer(benchmark=benchmark)

            # Get price data
            all_tickers = analyzer.SECTOR_TICKERS + [benchmark]
            price_data = await repo.get_price_data_for_rrg(all_tickers, lookback_days)

            if benchmark not in price_data:
                return {
                    "job_id": job_id,
                    "status": "no_data",
                    "message": f"Benchmark {benchmark} data not available",
                }

            # Check which sectors have data
            available_sectors = [t for t in analyzer.SECTOR_TICKERS if t in price_data]
            if not available_sectors:
                return {
                    "job_id": job_id,
                    "status": "no_data",
                    "message": "No sector ETF data available",
                }

            # Run RRG analysis
            results = analyzer.analyze_all_sectors(price_data, price_data[benchmark])

            if not results:
                return {
                    "job_id": job_id,
                    "status": "failed",
                    "message": "RRG calculation failed - insufficient data",
                }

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

            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            return {
                "job_id": job_id,
                "status": "completed",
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
                "leading_sectors": quadrants["Leading"],
                "duration": duration,
            }

        except Exception as e:
            return {
                "job_id": job_id,
                "status": "failed",
                "error": str(e),
            }
