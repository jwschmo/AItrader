"""
RRG (Relative Rotation Graph) data models for TimescaleDB storage.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Column, DateTime, Float, Index, Integer, String, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class RRGAnalysis(Base):
    """
    Relative Rotation Graph analysis for sector ETFs.
    Tracks relative strength and momentum for sector rotation strategy.
    """

    __tablename__ = "rrg_analysis"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    ticker = Column(String(20), nullable=False, index=True)
    benchmark = Column(String(20), nullable=False, default="SPY")  # Usually SPY

    # Relative Strength Metrics
    raw_rs = Column(Float, nullable=False)  # Ticker/Benchmark ratio
    rs_ratio = Column(Float, nullable=False)  # Normalized to 100 (100 = neutral)
    rs_momentum = Column(Float, nullable=False)  # Rate of change of RS-Ratio

    # Quadrant Classification
    quadrant = Column(
        String(20), nullable=False
    )  # Leading, Improving, Lagging, Weakening

    # Additional Context
    ticker_price = Column(Float, nullable=True)
    benchmark_price = Column(Float, nullable=True)

    # Performance metrics (for reference)
    ticker_return_13w = Column(Float, nullable=True)  # 13-week return
    benchmark_return_13w = Column(Float, nullable=True)

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("ticker", "timestamp", "benchmark", name="uq_rrg_analysis"),
        Index("idx_rrg_ticker_time", "ticker", "timestamp"),
        Index("idx_rrg_quadrant", "quadrant", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<RRGAnalysis({self.ticker}, {self.timestamp}, {self.quadrant}, RS={self.rs_ratio:.2f})>"


class RRGSnapshot(Base):
    """
    Daily snapshot of all sectors for efficient querying.
    Denormalized table for quick dashboard queries.
    """

    __tablename__ = "rrg_snapshot"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, unique=True, index=True)
    benchmark = Column(String(20), nullable=False, default="SPY")

    # Count of sectors in each quadrant
    leading_count = Column(Integer, default=0)
    improving_count = Column(Integer, default=0)
    lagging_count = Column(Integer, default=0)
    weakening_count = Column(Integer, default=0)

    # Leading sectors (comma-separated)
    leading_sectors = Column(String(200), nullable=True)
    improving_sectors = Column(String(200), nullable=True)
    lagging_sectors = Column(String(200), nullable=True)
    weakening_sectors = Column(String(200), nullable=True)

    # Overall market rotation signal
    rotation_signal = Column(
        String(20), nullable=True
    )  # bullish, neutral, bearish, defensive

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<RRGSnapshot({self.timestamp}, Leading={self.leading_count})>"
