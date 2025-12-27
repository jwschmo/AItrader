"""
Repository for volatility surface database operations.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.options_data import IVRankData, OptionsChainSnapshot, VolSurfaceSnapshot
from shared.models.market_data import PriceData


class VolSurfaceRepository:
    """
    Repository for volatility surface and options CRUD operations.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_iv_rank_data(self, analyses: List[dict]) -> int:
        """
        Insert or update IV Rank data using PostgreSQL upsert.

        Args:
            analyses: List of IV rank data dictionaries

        Returns:
            Number of records inserted/updated
        """
        if not analyses:
            return 0

        stmt = insert(IVRankData).values(analyses)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_iv_rank_data",
            set_={
                "current_iv": stmt.excluded.current_iv,
                "iv_percentile": stmt.excluded.iv_percentile,
                "iv_52w_high": stmt.excluded.iv_52w_high,
                "iv_52w_low": stmt.excluded.iv_52w_low,
                "iv_mean": stmt.excluded.iv_mean,
                "iv_std": stmt.excluded.iv_std,
                "hv_20d": stmt.excluded.hv_20d,
                "iv_hv_diff": stmt.excluded.iv_hv_diff,
                "put_call_skew": stmt.excluded.put_call_skew,
                "skew_direction": stmt.excluded.skew_direction,
                "total_call_volume": stmt.excluded.total_call_volume,
                "total_put_volume": stmt.excluded.total_put_volume,
                "put_call_volume_ratio": stmt.excluded.put_call_volume_ratio,
                "total_call_oi": stmt.excluded.total_call_oi,
                "total_put_oi": stmt.excluded.total_put_oi,
                "put_call_oi_ratio": stmt.excluded.put_call_oi_ratio,
                "vol_signal": stmt.excluded.vol_signal,
                "confidence": stmt.excluded.confidence,
            },
        )

        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount

    async def get_latest_iv_rank(self, ticker: str) -> Optional[IVRankData]:
        """
        Get the most recent IV Rank analysis for a ticker.

        Args:
            ticker: Stock ticker

        Returns:
            IVRankData or None
        """
        stmt = (
            select(IVRankData)
            .where(IVRankData.ticker == ticker)
            .order_by(IVRankData.timestamp.desc())
            .limit(1)
        )

        result = await self.session.execute(stmt)
        return result.scalar()

    async def get_iv_rank_history(
        self,
        ticker: str,
        start_date: datetime,
        end_date: datetime,
    ) -> List[IVRankData]:
        """
        Get IV Rank history for a ticker.

        Args:
            ticker: Stock ticker
            start_date: Start date
            end_date: End date

        Returns:
            List of IVRankData objects
        """
        stmt = (
            select(IVRankData)
            .where(IVRankData.ticker == ticker)
            .where(IVRankData.timestamp >= start_date)
            .where(IVRankData.timestamp <= end_date)
            .order_by(IVRankData.timestamp)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_tickers_by_signal(
        self, vol_signal: str, min_confidence: float = 0.7
    ) -> List[IVRankData]:
        """
        Get all tickers with a specific volatility signal.

        Args:
            vol_signal: sell_premium, buy_premium, or neutral
            min_confidence: Minimum confidence threshold

        Returns:
            List of IVRankData objects
        """
        # Get latest timestamp
        latest_timestamp_stmt = (
            select(IVRankData.timestamp)
            .order_by(IVRankData.timestamp.desc())
            .limit(1)
        )
        result = await self.session.execute(latest_timestamp_stmt)
        latest_timestamp = result.scalar()

        if not latest_timestamp:
            return []

        # Get all tickers with that signal
        stmt = (
            select(IVRankData)
            .where(IVRankData.vol_signal == vol_signal)
            .where(IVRankData.confidence >= min_confidence)
            .where(IVRankData.timestamp == latest_timestamp)
            .order_by(IVRankData.iv_percentile.desc())
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_price_data_for_hv(
        self, ticker: str, lookback_days: int = 252
    ) -> Optional[pd.DataFrame]:
        """
        Get price data for historical volatility calculation.

        Args:
            ticker: Stock ticker
            lookback_days: Days of history to fetch

        Returns:
            DataFrame with price data or None
        """
        start_date = datetime.utcnow() - timedelta(days=lookback_days)
        end_date = datetime.utcnow()

        stmt = (
            select(PriceData)
            .where(PriceData.ticker == ticker)
            .where(PriceData.timestamp >= start_date)
            .where(PriceData.timestamp <= end_date)
            .order_by(PriceData.timestamp)
        )

        result = await self.session.execute(stmt)
        prices = list(result.scalars().all())

        if not prices:
            return None

        # Convert to DataFrame
        df = pd.DataFrame([
            {
                'timestamp': p.timestamp,
                'close': p.close,
            }
            for p in prices
        ])
        df.set_index('timestamp', inplace=True)
        return df

    async def upsert_vol_surface_snapshot(self, snapshot: dict) -> None:
        """
        Insert or update vol surface snapshot.

        Args:
            snapshot: Vol surface snapshot dictionary
        """
        stmt = insert(VolSurfaceSnapshot).values(snapshot)
        stmt = stmt.on_conflict_do_update(
            index_elements=["timestamp", "ticker"],
            set_={
                "iv_rank": stmt.excluded.iv_rank,
                "current_iv": stmt.excluded.current_iv,
                "iv_trend": stmt.excluded.iv_trend,
                "term_structure": stmt.excluded.term_structure,
                "front_month_iv": stmt.excluded.front_month_iv,
                "back_month_iv": stmt.excluded.back_month_iv,
                "term_spread": stmt.excluded.term_spread,
                "put_skew": stmt.excluded.put_skew,
                "call_skew": stmt.excluded.call_skew,
                "overall_skew": stmt.excluded.overall_skew,
                "put_call_ratio": stmt.excluded.put_call_ratio,
                "fear_gauge": stmt.excluded.fear_gauge,
                "preferred_strategy": stmt.excluded.preferred_strategy,
                "sell_premium": stmt.excluded.sell_premium,
                "optimal_dte": stmt.excluded.optimal_dte,
            },
        )

        await self.session.execute(stmt)
        await self.session.commit()

    async def get_latest_vol_surface(self, ticker: str) -> Optional[VolSurfaceSnapshot]:
        """
        Get latest vol surface snapshot for a ticker.

        Args:
            ticker: Stock ticker

        Returns:
            VolSurfaceSnapshot or None
        """
        stmt = (
            select(VolSurfaceSnapshot)
            .where(VolSurfaceSnapshot.ticker == ticker)
            .order_by(VolSurfaceSnapshot.timestamp.desc())
            .limit(1)
        )

        result = await self.session.execute(stmt)
        return result.scalar()
