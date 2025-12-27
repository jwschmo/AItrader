"""
Celery tasks for Volatility Surface Service.
"""
import uuid
from datetime import datetime, timedelta
from typing import List

import pandas as pd

from shared.celery_app import celery_app
from shared.utils import get_timescale_session

from .analyzers import IVAnalyzer
from .fetchers import OptionsFetcher
from .repositories import VolSurfaceRepository


@celery_app.task(name="services.volsurface-service.tasks.calculate_iv_rank_task")
async def calculate_iv_rank_task(
    tickers: List[str] = None,
) -> dict:
    """
    Calculate IV Rank for tickers and store in database.

    Args:
        tickers: List of tickers to analyze (default: common ETFs)

    Returns:
        Task result dictionary
    """
    job_id = str(uuid.uuid4())
    started_at = datetime.utcnow()

    # Default tickers if not specified
    if not tickers:
        tickers = [
            "SPY", "QQQ", "IWM",  # Indices
            "XLK", "XLF", "XLV", "XLE", "XLI", "XLY", "XLP", "XLU", "XLB", "XLRE", "XLC",  # Sectors
        ]

    async with get_timescale_session() as session:
        try:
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

                    current_iv = iv_data["current_iv"]
                    otm_call_iv = iv_data.get("otm_call_iv")
                    otm_put_iv = iv_data.get("otm_put_iv")

                    # Get historical IV (for now, we'll use a simple approach)
                    # In production, you'd store historical IV in database
                    # For now, fetch price data and calculate HV as proxy for historical IV range
                    price_data = await repo.get_price_data_for_hv(ticker, lookback_days=252)

                    if price_data is None or len(price_data) < 100:
                        failed_tickers.append(ticker)
                        continue

                    # Calculate historical volatility series
                    # We'll use this as a proxy for historical IV range
                    prices = price_data['close']

                    # Create a rolling HV series as proxy for historical IV
                    # This is a simplification - ideally we'd store actual historical IV
                    hvs = []
                    for i in range(20, len(prices)):
                        window_prices = prices.iloc[i-20:i]
                        log_returns = (window_prices / window_prices.shift(1)).apply(lambda x: pd.np.log(x))
                        hv = log_returns.std() * pd.np.sqrt(252) * 100
                        hvs.append(hv)

                    historical_iv = pd.Series(hvs)

                    # Run IV Rank analysis
                    analysis = analyzer.analyze(
                        ticker=ticker,
                        current_iv=current_iv,
                        historical_iv=historical_iv,
                        prices=prices,
                        otm_put_iv=otm_put_iv,
                        otm_call_iv=otm_call_iv,
                        put_call_volume_ratio=iv_data.get("put_call_volume_ratio"),
                        put_call_oi_ratio=iv_data.get("put_call_oi_ratio"),
                    )

                    if not analysis:
                        failed_tickers.append(ticker)
                        continue

                    # Store result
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
                    continue

            # Store all results
            if results:
                records_saved = await repo.upsert_iv_rank_data(results)
            else:
                records_saved = 0

            # Create summary snapshot (for the most liquid ticker, typically SPY)
            if "SPY" in [r["ticker"] for r in results]:
                spy_result = next(r for r in results if r["ticker"] == "SPY")
                strategy = analyzer.get_recommended_strategy(
                    spy_result["vol_signal"],
                    spy_result["skew_direction"],
                    spy_result["iv_percentile"],
                )

                snapshot = {
                    "timestamp": spy_result["timestamp"],
                    "ticker": "SPY",
                    "iv_rank": spy_result["iv_percentile"],
                    "current_iv": spy_result["current_iv"],
                    "iv_trend": "stable",  # Could be calculated from recent history
                    "put_skew": spy_result.get("put_call_skew"),
                    "put_call_ratio": spy_result.get("put_call_volume_ratio"),
                    "preferred_strategy": strategy,
                    "sell_premium": spy_result["vol_signal"] == "sell_premium",
                }

                await repo.upsert_vol_surface_snapshot(snapshot)

            completed_at = datetime.utcnow()
            duration = (completed_at - started_at).total_seconds()

            return {
                "job_id": job_id,
                "status": "completed",
                "tickers_requested": len(tickers),
                "tickers_analyzed": len(results),
                "tickers_failed": len(failed_tickers),
                "failed_tickers": failed_tickers,
                "records_saved": records_saved,
                "duration": duration,
            }

        except Exception as e:
            return {
                "job_id": job_id,
                "status": "failed",
                "error": str(e),
            }
