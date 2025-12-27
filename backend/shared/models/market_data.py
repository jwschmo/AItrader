"""
Market data models for TimescaleDB storage.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, Float, Index, Integer, String, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class PriceData(Base):
    """
    OHLCV price data for stocks and ETFs.
    Optimized for TimescaleDB with time-based partitioning.
    """

    __tablename__ = "price_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(20), nullable=False, index=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    open = Column(Float, nullable=False)
    high = Column(Float, nullable=False)
    low = Column(Float, nullable=False)
    close = Column(Float, nullable=False)
    volume = Column(Float, nullable=False)
    adjusted_close = Column(Float, nullable=True)

    # Metadata
    source = Column(String(50), nullable=False)  # polygon, yfinance, tradier
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("ticker", "timestamp", "source", name="uq_price_data"),
        Index("idx_price_ticker_time", "ticker", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<PriceData({self.ticker}, {self.timestamp}, close={self.close})>"


class VIXComplexData(Base):
    """
    VIX complex data (VIX, VVIX, VIX9D, VIX3M).
    """

    __tablename__ = "vix_complex_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, unique=True, index=True)

    # VIX Complex
    vix = Column(Float, nullable=True)
    vvix = Column(Float, nullable=True)
    vix9d = Column(Float, nullable=True)  # Short-term (9-day)
    vix3m = Column(Float, nullable=True)  # Mid-term (3-month)
    vix6m = Column(Float, nullable=True)  # Long-term (6-month)

    # SPY Data for VRP calculation
    spy_close = Column(Float, nullable=True)
    spy_realized_vol = Column(Float, nullable=True)  # 20-day realized volatility

    # Calculated Metrics
    term_structure = Column(String(20), nullable=True)  # contango, backwardation
    vrp = Column(Float, nullable=True)  # Volatility Risk Premium (IV - RV)
    vix_vvix_ratio = Column(Float, nullable=True)

    # Metadata
    source = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<VIXComplexData({self.timestamp}, VIX={self.vix})>"


class VolatilityRegime(Base):
    """
    Classified volatility regime history.
    """

    __tablename__ = "volatility_regime"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, unique=True, index=True)

    # Regime Classification
    regime = Column(String(20), nullable=False)  # Complacent, Normal, Elevated, Crisis
    regime_score = Column(Float, nullable=False)  # Numeric score 0-100

    # VIX Metrics
    vix = Column(Float, nullable=False)
    vvix = Column(Float, nullable=False)
    vix9d = Column(Float, nullable=True)
    vix3m = Column(Float, nullable=True)

    # Term Structure
    term_structure = Column(String(20), nullable=False)
    term_spread = Column(Float, nullable=True)  # VIX3M - VIX

    # Risk Premium
    vrp = Column(Float, nullable=True)
    spy_realized_vol = Column(Float, nullable=True)

    # Change Metrics
    vix_change_1d = Column(Float, nullable=True)
    vix_change_5d = Column(Float, nullable=True)
    vix_change_20d = Column(Float, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<VolatilityRegime({self.timestamp}, regime={self.regime})>"


class DataIngestionLog(Base):
    """
    Log of data ingestion runs for monitoring and debugging.
    """

    __tablename__ = "data_ingestion_log"

    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String(100), nullable=False, unique=True, index=True)
    job_type = Column(String(50), nullable=False)  # daily_prices, vix_complex, options_chain
    status = Column(String(20), nullable=False)  # started, completed, failed
    source = Column(String(50), nullable=False)
    tickers = Column(String(500), nullable=True)  # Comma-separated list

    # Metrics
    records_fetched = Column(Integer, default=0)
    records_inserted = Column(Integer, default=0)
    records_updated = Column(Integer, default=0)
    records_failed = Column(Integer, default=0)

    # Timing
    started_at = Column(DateTime, nullable=False)
    completed_at = Column(DateTime, nullable=True)
    duration_seconds = Column(Float, nullable=True)

    # Error info
    error_message = Column(String(1000), nullable=True)

    def __repr__(self) -> str:
        return f"<DataIngestionLog({self.job_id}, status={self.status})>"
