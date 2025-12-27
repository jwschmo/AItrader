"""
Repository for RRG analysis database operations.
"""
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import pandas as pd
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.market_data import PriceData
from shared.models.rrg_data import RRGAnalysis, RRGSnapshot


class RRGRepository:
    """
    Repository for RRG analysis CRUD operations.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_rrg_analysis(self, analyses: List[dict]) -> int:
        """
        Insert or update RRG analysis data using PostgreSQL upsert.

        Args:
            analyses: List of RRG analysis dictionaries

        Returns:
            Number of records inserted/updated
        """
        if not analyses:
            return 0

        stmt = insert(RRGAnalysis).values(analyses)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_rrg_analysis",
            set_={
                "raw_rs": stmt.excluded.raw_rs,
                "rs_ratio": stmt.excluded.rs_ratio,
                "rs_momentum": stmt.excluded.rs_momentum,
                "quadrant": stmt.excluded.quadrant,
                "ticker_price": stmt.excluded.ticker_price,
                "benchmark_price": stmt.excluded.benchmark_price,
                "ticker_return_13w": stmt.excluded.ticker_return_13w,
                "benchmark_return_13w": stmt.excluded.benchmark_return_13w,
            },
        )

        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount

    async def upsert_rrg_snapshot(self, snapshot: dict) -> None:
        """
        Insert or update RRG snapshot data.

        Args:
            snapshot: RRG snapshot dictionary
        """
        stmt = insert(RRGSnapshot).values(snapshot)
        stmt = stmt.on_conflict_do_update(
            index_elements=["timestamp"],
            set_={
                "benchmark": stmt.excluded.benchmark,
                "leading_count": stmt.excluded.leading_count,
                "improving_count": stmt.excluded.improving_count,
                "lagging_count": stmt.excluded.lagging_count,
                "weakening_count": stmt.excluded.weakening_count,
                "leading_sectors": stmt.excluded.leading_sectors,
                "improving_sectors": stmt.excluded.improving_sectors,
                "lagging_sectors": stmt.excluded.lagging_sectors,
                "weakening_sectors": stmt.excluded.weakening_sectors,
                "rotation_signal": stmt.excluded.rotation_signal,
            },
        )

        await self.session.execute(stmt)
        await self.session.commit()

    async def get_latest_rrg_analysis(
        self, benchmark: str = "SPY", limit: int = 11
    ) -> List[RRGAnalysis]:
        """
        Get the most recent RRG analysis for all sectors.

        Args:
            benchmark: Benchmark ticker (default: SPY)
            limit: Maximum number of results

        Returns:
            List of RRGAnalysis objects
        """
        # Get latest timestamp
        latest_timestamp_stmt = (
            select(RRGAnalysis.timestamp)
            .where(RRGAnalysis.benchmark == benchmark)
            .order_by(RRGAnalysis.timestamp.desc())
            .limit(1)
        )
        result = await self.session.execute(latest_timestamp_stmt)
        latest_timestamp = result.scalar()

        if not latest_timestamp:
            return []

        # Get all analyses for that timestamp
        stmt = (
            select(RRGAnalysis)
            .where(RRGAnalysis.benchmark == benchmark)
            .where(RRGAnalysis.timestamp == latest_timestamp)
            .order_by(RRGAnalysis.ticker)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_rrg_history(
        self,
        ticker: str,
        start_date: datetime,
        end_date: datetime,
        benchmark: str = "SPY",
    ) -> List[RRGAnalysis]:
        """
        Get RRG analysis history for a specific ticker.

        Args:
            ticker: Sector ticker
            start_date: Start date
            end_date: End date
            benchmark: Benchmark ticker

        Returns:
            List of RRGAnalysis objects
        """
        stmt = (
            select(RRGAnalysis)
            .where(RRGAnalysis.ticker == ticker)
            .where(RRGAnalysis.benchmark == benchmark)
            .where(RRGAnalysis.timestamp >= start_date)
            .where(RRGAnalysis.timestamp <= end_date)
            .order_by(RRGAnalysis.timestamp)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_rrg_snapshot(self, as_of_date: Optional[datetime] = None) -> Optional[RRGSnapshot]:
        """
        Get RRG snapshot for a specific date.

        Args:
            as_of_date: Date to query (default: latest)

        Returns:
            RRGSnapshot or None
        """
        stmt = select(RRGSnapshot)

        if as_of_date:
            stmt = stmt.where(RRGSnapshot.timestamp == as_of_date)
        else:
            stmt = stmt.order_by(RRGSnapshot.timestamp.desc()).limit(1)

        result = await self.session.execute(stmt)
        return result.scalar()

    async def get_sectors_by_quadrant(
        self, quadrant: str, as_of_date: Optional[datetime] = None, benchmark: str = "SPY"
    ) -> List[RRGAnalysis]:
        """
        Get all sectors in a specific quadrant.

        Args:
            quadrant: Quadrant name (Leading, Improving, Lagging, Weakening)
            as_of_date: Date to query (default: latest)
            benchmark: Benchmark ticker

        Returns:
            List of RRGAnalysis objects
        """
        if as_of_date is None:
            # Get latest timestamp
            latest_timestamp_stmt = (
                select(RRGAnalysis.timestamp)
                .where(RRGAnalysis.benchmark == benchmark)
                .order_by(RRGAnalysis.timestamp.desc())
                .limit(1)
            )
            result = await self.session.execute(latest_timestamp_stmt)
            as_of_date = result.scalar()

            if not as_of_date:
                return []

        stmt = (
            select(RRGAnalysis)
            .where(RRGAnalysis.quadrant == quadrant)
            .where(RRGAnalysis.benchmark == benchmark)
            .where(RRGAnalysis.timestamp == as_of_date)
            .order_by(RRGAnalysis.rs_ratio.desc())
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def get_price_data_for_rrg(
        self, tickers: List[str], lookback_days: int = 150
    ) -> Dict[str, pd.DataFrame]:
        """
        Get price data for RRG calculation.

        Args:
            tickers: List of tickers to fetch
            lookback_days: Days of history to fetch (default: 150, min 85 required)

        Returns:
            Dict mapping ticker -> DataFrame with price data
        """
        start_date = datetime.utcnow() - timedelta(days=lookback_days)
        end_date = datetime.utcnow()

        result = {}

        for ticker in tickers:
            stmt = (
                select(PriceData)
                .where(PriceData.ticker == ticker)
                .where(PriceData.timestamp >= start_date)
                .where(PriceData.timestamp <= end_date)
                .order_by(PriceData.timestamp)
            )

            query_result = await self.session.execute(stmt)
            prices = list(query_result.scalars().all())

            if prices:
                # Convert to DataFrame
                df = pd.DataFrame([
                    {
                        'timestamp': p.timestamp,
                        'open': p.open,
                        'high': p.high,
                        'low': p.low,
                        'close': p.close,
                        'volume': p.volume,
                    }
                    for p in prices
                ])
                df.set_index('timestamp', inplace=True)
                result[ticker] = df

        return result
