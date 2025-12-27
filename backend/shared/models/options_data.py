"""
Options and volatility surface data models for TimescaleDB storage.
"""
from datetime import datetime
from typing import Optional

from sqlalchemy import Boolean, Column, DateTime, Float, Index, Integer, String, UniqueConstraint
from sqlalchemy.ext.declarative import declarative_base

Base = declarative_base()


class IVRankData(Base):
    """
    IV Rank and volatility metrics for options trading.

    IV Rank = Current IV's percentile rank over the past 52 weeks.
    - 0 = Lowest IV in the past year
    - 100 = Highest IV in the past year
    - High IV Rank (>70) = Expensive options → Sell premium
    - Low IV Rank (<30) = Cheap options → Buy premium
    """

    __tablename__ = "iv_rank_data"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    ticker = Column(String(20), nullable=False, index=True)

    # Current Implied Volatility
    current_iv = Column(Float, nullable=False)  # Current ATM IV (%)
    iv_percentile = Column(Float, nullable=False)  # 0-100, where it stands vs 52-week range

    # IV Range (52 weeks)
    iv_52w_high = Column(Float, nullable=True)
    iv_52w_low = Column(Float, nullable=True)
    iv_mean = Column(Float, nullable=True)
    iv_std = Column(Float, nullable=True)

    # Historical Volatility Comparison
    hv_20d = Column(Float, nullable=True)  # 20-day historical volatility
    iv_hv_diff = Column(Float, nullable=True)  # IV - HV (premium/discount)

    # Put-Call Skew
    put_call_skew = Column(Float, nullable=True)  # OTM Put IV - OTM Call IV
    skew_direction = Column(String(20), nullable=True)  # put_heavy, call_heavy, neutral

    # Volume & Open Interest
    total_call_volume = Column(Integer, nullable=True)
    total_put_volume = Column(Integer, nullable=True)
    put_call_volume_ratio = Column(Float, nullable=True)
    total_call_oi = Column(Integer, nullable=True)
    total_put_oi = Column(Integer, nullable=True)
    put_call_oi_ratio = Column(Float, nullable=True)

    # Trading Signal
    vol_signal = Column(String(20), nullable=True)  # sell_premium, buy_premium, neutral
    confidence = Column(Float, nullable=True)  # 0-1 confidence score

    # Metadata
    source = Column(String(50), nullable=False)  # polygon, tradier, etc
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("ticker", "timestamp", name="uq_iv_rank_data"),
        Index("idx_iv_rank_ticker_time", "ticker", "timestamp"),
        Index("idx_iv_rank_signal", "vol_signal", "timestamp"),
    )

    def __repr__(self) -> str:
        return f"<IVRankData({self.ticker}, {self.timestamp}, IV={self.current_iv:.1f}, Rank={self.iv_percentile:.0f})>"


class OptionsChainSnapshot(Base):
    """
    Options chain snapshot for a specific ticker and expiration.
    Stores aggregated metrics, not individual option contracts.
    """

    __tablename__ = "options_chain_snapshot"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, index=True)
    ticker = Column(String(20), nullable=False, index=True)
    expiration_date = Column(DateTime, nullable=False)

    # Underlying
    underlying_price = Column(Float, nullable=False)
    days_to_expiration = Column(Integer, nullable=False)

    # ATM Metrics (closest to underlying price)
    atm_strike = Column(Float, nullable=True)
    atm_call_iv = Column(Float, nullable=True)
    atm_put_iv = Column(Float, nullable=True)
    atm_call_volume = Column(Integer, nullable=True)
    atm_put_volume = Column(Integer, nullable=True)

    # OTM Calls (for upside bets)
    otm_call_avg_iv = Column(Float, nullable=True)  # Average IV for OTM calls
    otm_call_volume = Column(Integer, nullable=True)

    # OTM Puts (for downside protection)
    otm_put_avg_iv = Column(Float, nullable=True)  # Average IV for OTM puts
    otm_put_volume = Column(Integer, nullable=True)

    # Skew (OTM Put IV - OTM Call IV)
    vertical_skew = Column(Float, nullable=True)
    skew_ratio = Column(Float, nullable=True)  # OTM Put IV / OTM Call IV

    # Greeks Aggregates
    total_call_delta = Column(Float, nullable=True)
    total_put_delta = Column(Float, nullable=True)
    total_gamma = Column(Float, nullable=True)
    total_vega = Column(Float, nullable=True)

    # Metadata
    source = Column(String(50), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("ticker", "timestamp", "expiration_date", name="uq_options_snapshot"),
        Index("idx_options_ticker_time", "ticker", "timestamp"),
        Index("idx_options_expiration", "expiration_date"),
    )

    def __repr__(self) -> str:
        return f"<OptionsChain({self.ticker}, {self.expiration_date}, DTE={self.days_to_expiration})>"


class VolSurfaceSnapshot(Base):
    """
    Daily snapshot of vol surface characteristics.
    Captures overall market view of volatility across strikes and expirations.
    """

    __tablename__ = "vol_surface_snapshot"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, nullable=False, unique=True, index=True)
    ticker = Column(String(20), nullable=False, index=True)

    # Overall IV Metrics
    iv_rank = Column(Float, nullable=False)  # Current IV percentile rank
    current_iv = Column(Float, nullable=False)
    iv_trend = Column(String(20), nullable=True)  # rising, falling, stable

    # Term Structure
    term_structure = Column(String(20), nullable=True)  # normal, inverted, flat
    front_month_iv = Column(Float, nullable=True)  # Near-term IV
    back_month_iv = Column(Float, nullable=True)  # Long-term IV
    term_spread = Column(Float, nullable=True)  # Back - Front

    # Skew Metrics
    put_skew = Column(Float, nullable=True)  # OTM Put premium
    call_skew = Column(Float, nullable=True)  # OTM Call premium
    overall_skew = Column(String(20), nullable=True)  # put_heavy, balanced, call_heavy

    # Market Sentiment Indicators
    put_call_ratio = Column(Float, nullable=True)
    fear_gauge = Column(String(20), nullable=True)  # complacent, normal, fearful, panic

    # Trading Recommendations
    preferred_strategy = Column(String(50), nullable=True)  # iron_condor, long_straddle, etc
    sell_premium = Column(Boolean, nullable=True)  # True if should sell, False if buy
    optimal_dte = Column(Integer, nullable=True)  # Days to expiration for trades

    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    def __repr__(self) -> str:
        return f"<VolSurface({self.ticker}, {self.timestamp}, IVRank={self.iv_rank:.0f})>"
