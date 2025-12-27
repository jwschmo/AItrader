"""
Repository for market data database operations.
"""
from datetime import datetime
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from shared.models.market_data import (
    DataIngestionLog,
    PriceData,
    VIXComplexData,
    VolatilityRegime,
)


class MarketDataRepository:
    """
    Repository for market data CRUD operations.
    """

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_price_data(self, prices: List[dict]) -> int:
        """
        Insert or update price data using PostgreSQL upsert.

        Args:
            prices: List of price data dictionaries

        Returns:
            Number of records inserted/updated
        """
        if not prices:
            return 0

        stmt = insert(PriceData).values(prices)
        stmt = stmt.on_conflict_do_update(
            constraint="uq_price_data",
            set_={
                "open": stmt.excluded.open,
                "high": stmt.excluded.high,
                "low": stmt.excluded.low,
                "close": stmt.excluded.close,
                "volume": stmt.excluded.volume,
                "adjusted_close": stmt.excluded.adjusted_close,
            },
        )

        result = await self.session.execute(stmt)
        await self.session.commit()
        return result.rowcount

    async def get_price_data(
        self, ticker: str, start_date: datetime, end_date: datetime
    ) -> List[PriceData]:
        """
        Get price data for a ticker within date range.

        Args:
            ticker: Stock ticker
            start_date: Start date
            end_date: End date

        Returns:
            List of PriceData objects
        """
        stmt = (
            select(PriceData)
            .where(PriceData.ticker == ticker)
            .where(PriceData.timestamp >= start_date)
            .where(PriceData.timestamp <= end_date)
            .order_by(PriceData.timestamp)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def upsert_vix_complex(self, vix_data: dict) -> None:
        """
        Insert or update VIX complex data.

        Args:
            vix_data: VIX complex data dictionary
        """
        stmt = insert(VIXComplexData).values(vix_data)
        stmt = stmt.on_conflict_do_update(
            index_elements=["timestamp"],
            set_={
                "vix": stmt.excluded.vix,
                "vvix": stmt.excluded.vvix,
                "vix9d": stmt.excluded.vix9d,
                "vix3m": stmt.excluded.vix3m,
                "vix6m": stmt.excluded.vix6m,
                "spy_close": stmt.excluded.spy_close,
                "spy_realized_vol": stmt.excluded.spy_realized_vol,
                "term_structure": stmt.excluded.term_structure,
                "vrp": stmt.excluded.vrp,
                "vix_vvix_ratio": stmt.excluded.vix_vvix_ratio,
            },
        )

        await self.session.execute(stmt)
        await self.session.commit()

    async def get_latest_vix_complex(self) -> Optional[VIXComplexData]:
        """
        Get the most recent VIX complex data.

        Returns:
            VIXComplexData or None
        """
        stmt = select(VIXComplexData).order_by(VIXComplexData.timestamp.desc()).limit(1)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_vix_complex_history(
        self, start_date: datetime, end_date: datetime
    ) -> List[VIXComplexData]:
        """
        Get VIX complex data history.

        Args:
            start_date: Start date
            end_date: End date

        Returns:
            List of VIXComplexData
        """
        stmt = (
            select(VIXComplexData)
            .where(VIXComplexData.timestamp >= start_date)
            .where(VIXComplexData.timestamp <= end_date)
            .order_by(VIXComplexData.timestamp)
        )

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def insert_volatility_regime(self, regime_data: dict) -> VolatilityRegime:
        """
        Insert volatility regime classification.

        Args:
            regime_data: Regime data dictionary

        Returns:
            Created VolatilityRegime object
        """
        regime = VolatilityRegime(**regime_data)
        self.session.add(regime)
        await self.session.commit()
        await self.session.refresh(regime)
        return regime

    async def get_latest_regime(self) -> Optional[VolatilityRegime]:
        """
        Get the most recent volatility regime.

        Returns:
            VolatilityRegime or None
        """
        stmt = select(VolatilityRegime).order_by(VolatilityRegime.timestamp.desc()).limit(1)

        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_ingestion_log(self, log_data: dict) -> DataIngestionLog:
        """
        Create data ingestion log entry.

        Args:
            log_data: Log data dictionary

        Returns:
            Created DataIngestionLog object
        """
        log = DataIngestionLog(**log_data)
        self.session.add(log)
        await self.session.commit()
        await self.session.refresh(log)
        return log

    async def update_ingestion_log(self, job_id: str, updates: dict) -> None:
        """
        Update ingestion log entry.

        Args:
            job_id: Job ID
            updates: Fields to update
        """
        stmt = select(DataIngestionLog).where(DataIngestionLog.job_id == job_id)
        result = await self.session.execute(stmt)
        log = result.scalar_one_or_none()

        if log:
            for key, value in updates.items():
                setattr(log, key, value)
            await self.session.commit()

    async def get_latest_price_timestamp(self, ticker: str) -> Optional[datetime]:
        """
        Get the latest timestamp for a ticker's price data.

        Args:
            ticker: Stock ticker

        Returns:
            Latest timestamp or None
        """
        stmt = (
            select(PriceData.timestamp)
            .where(PriceData.ticker == ticker)
            .order_by(PriceData.timestamp.desc())
            .limit(1)
        )

        result = await self.session.execute(stmt)
        timestamp = result.scalar_one_or_none()
        return timestamp
