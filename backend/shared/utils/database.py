"""
Database connection utilities for HedgeFundFlow.
"""
from contextlib import asynccontextmanager
from typing import AsyncGenerator

from sqlalchemy import create_engine, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import Session, sessionmaker

from shared.config import settings


# Async engine for TimescaleDB (time-series data)
timescale_async_engine = create_async_engine(
    settings.timescale_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Sync engine for TimescaleDB (for migrations)
timescale_sync_engine = create_engine(
    settings.timescale_url.replace("+asyncpg", ""),
    echo=settings.debug,
    pool_pre_ping=True,
)

# Async engine for PostgreSQL (OLTP)
postgres_async_engine = create_async_engine(
    settings.postgres_url,
    echo=settings.debug,
    pool_pre_ping=True,
    pool_size=10,
    max_overflow=20,
)

# Sync engine for PostgreSQL (for migrations)
postgres_sync_engine = create_engine(
    settings.postgres_sync_url,
    echo=settings.debug,
    pool_pre_ping=True,
)

# Session factories
AsyncTimescaleSession = sessionmaker(
    timescale_async_engine, class_=AsyncSession, expire_on_commit=False
)

AsyncPostgresSession = sessionmaker(
    postgres_async_engine, class_=AsyncSession, expire_on_commit=False
)


@asynccontextmanager
async def get_timescale_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get async TimescaleDB session.

    Yields:
        AsyncSession instance
    """
    async with AsyncTimescaleSession() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


@asynccontextmanager
async def get_postgres_session() -> AsyncGenerator[AsyncSession, None]:
    """
    Get async PostgreSQL session.

    Yields:
        AsyncSession instance
    """
    async with AsyncPostgresSession() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise
        finally:
            await session.close()


async def init_timescaledb() -> None:
    """
    Initialize TimescaleDB with hypertables and indexes.
    """
    from shared.models.market_data import Base as MarketDataBase
    from shared.models.rrg_data import Base as RRGBase
    from shared.models.options_data import Base as OptionsBase

    # Create tables for market data, RRG, and options
    async with timescale_async_engine.begin() as conn:
        await conn.run_sync(MarketDataBase.metadata.create_all)
        await conn.run_sync(RRGBase.metadata.create_all)
        await conn.run_sync(OptionsBase.metadata.create_all)

    # Convert to hypertables (TimescaleDB specific)
    # Enable TimescaleDB extension (in separate transaction)
    async with get_timescale_session() as session:
        try:
            await session.execute(text("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;"))
            await session.commit()
        except Exception as e:
            print(f"TimescaleDB extension already enabled: {e}")
            await session.rollback()

    # Create each hypertable in its own transaction
    hypertables = [
        ("price_data", "1 week"),
        ("vix_complex_data", "1 month"),
        ("volatility_regime", "1 month"),
        ("rrg_analysis", "1 month"),
        ("rrg_snapshot", "1 month"),
        ("iv_rank_data", "1 month"),
        ("options_chain_snapshot", "1 week"),
        ("vol_surface_snapshot", "1 month"),
    ]

    for table_name, interval in hypertables:
        async with get_timescale_session() as session:
            try:
                await session.execute(
                    text(f"""
                    SELECT create_hypertable('{table_name}', 'timestamp',
                        chunk_time_interval => INTERVAL '{interval}',
                        if_not_exists => TRUE
                    );
                    """)
                )
                await session.commit()
                print(f"✅ Created hypertable: {table_name}")
            except Exception as e:
                print(f"⚠️  Hypertable {table_name} skipped (may already exist): {str(e)[:100]}")
                await session.rollback()

    print("✅ TimescaleDB initialized successfully (including RRG and Vol Surface tables)")


async def init_postgres() -> None:
    """
    Initialize PostgreSQL with tables.
    """
    from shared.models.base import Base

    async with postgres_async_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    print("✅ PostgreSQL initialized successfully")
