"""
RRG (Relative Rotation Graph) Analyzer

Computes relative strength and momentum for sector rotation analysis.

Key Concepts:
- Relative Strength (RS): Sector performance vs benchmark (SPY)
- RS-Ratio: RS normalized to 100 (100 = neutral)
- RS-Momentum: Rate of change of RS-Ratio
- Quadrants: Leading, Improving, Lagging, Weakening
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class RRGResult:
    """Result of RRG analysis for a single sector."""

    ticker: str
    timestamp: datetime
    benchmark: str

    # Relative Strength metrics
    raw_rs: float  # Ticker/Benchmark ratio
    rs_ratio: float  # Normalized to 100
    rs_momentum: float  # Rate of change

    # Classification
    quadrant: str  # Leading, Improving, Lagging, Weakening

    # Context
    ticker_price: float
    benchmark_price: float
    ticker_return_13w: float
    benchmark_return_13w: float


class RRGAnalyzer:
    """
    Computes Relative Rotation Graph metrics for sector rotation.

    Standard RRG Parameters:
    - Lookback: 13 weeks (65 trading days) for RS calculation
    - Momentum: 4 weeks (20 trading days) for rate of change
    - Benchmark: SPY (S&P 500)
    """

    # 11 SPDR Sector ETFs
    SECTOR_TICKERS = [
        "XLK",  # Technology
        "XLF",  # Financials
        "XLV",  # Healthcare
        "XLE",  # Energy
        "XLI",  # Industrials
        "XLY",  # Consumer Discretionary
        "XLP",  # Consumer Staples
        "XLU",  # Utilities
        "XLB",  # Materials
        "XLRE", # Real Estate
        "XLC",  # Communications
    ]

    def __init__(
        self,
        rs_lookback_days: int = 65,  # 13 weeks
        momentum_lookback_days: int = 20,  # 4 weeks
        benchmark: str = "SPY",
    ):
        """
        Initialize RRG analyzer.

        Args:
            rs_lookback_days: Days for relative strength calculation
            momentum_lookback_days: Days for momentum calculation
            benchmark: Benchmark ticker (default: SPY)
        """
        self.rs_lookback_days = rs_lookback_days
        self.momentum_lookback_days = momentum_lookback_days
        self.benchmark = benchmark

    def calculate_relative_strength(
        self,
        ticker_prices: pd.Series,
        benchmark_prices: pd.Series,
    ) -> pd.Series:
        """
        Calculate relative strength ratio (Ticker / Benchmark).

        Args:
            ticker_prices: Time series of ticker prices
            benchmark_prices: Time series of benchmark prices

        Returns:
            Relative strength series
        """
        # Ensure aligned indices
        aligned = pd.DataFrame({
            'ticker': ticker_prices,
            'benchmark': benchmark_prices
        }).dropna()

        # Calculate ratio
        rs = aligned['ticker'] / aligned['benchmark']

        return rs

    def normalize_rs_to_ratio(
        self,
        rs: pd.Series,
        lookback_days: Optional[int] = None,
    ) -> pd.Series:
        """
        Normalize RS to RS-Ratio with 100 as neutral.

        RS-Ratio = (RS / MA(RS, lookback)) * 100

        Args:
            rs: Relative strength series
            lookback_days: Days for moving average (default: use class default)

        Returns:
            RS-Ratio normalized to 100
        """
        if lookback_days is None:
            lookback_days = self.rs_lookback_days

        # Calculate moving average of RS
        rs_ma = rs.rolling(window=lookback_days, min_periods=lookback_days // 2).mean()

        # Normalize to 100
        rs_ratio = (rs / rs_ma) * 100

        return rs_ratio

    def calculate_rs_momentum(
        self,
        rs_ratio: pd.Series,
        lookback_days: Optional[int] = None,
    ) -> pd.Series:
        """
        Calculate RS-Momentum (rate of change of RS-Ratio).

        RS-Momentum = RS-Ratio - RS-Ratio[lookback_days ago]

        Args:
            rs_ratio: RS-Ratio series
            lookback_days: Days for momentum calculation

        Returns:
            RS-Momentum series
        """
        if lookback_days is None:
            lookback_days = self.momentum_lookback_days

        # Rate of change
        rs_momentum = rs_ratio - rs_ratio.shift(lookback_days)

        return rs_momentum

    def classify_quadrant(
        self,
        rs_ratio: float,
        rs_momentum: float,
    ) -> str:
        """
        Classify sector into RRG quadrant.

        Quadrants:
        - Leading: RS > 100, Momentum > 0 (Strong & Getting Stronger)
        - Improving: RS < 100, Momentum > 0 (Weak but Improving)
        - Lagging: RS < 100, Momentum < 0 (Weak & Getting Weaker)
        - Weakening: RS > 100, Momentum < 0 (Strong but Losing Momentum)

        Args:
            rs_ratio: RS-Ratio value
            rs_momentum: RS-Momentum value

        Returns:
            Quadrant name
        """
        if rs_ratio >= 100 and rs_momentum >= 0:
            return "Leading"
        elif rs_ratio < 100 and rs_momentum >= 0:
            return "Improving"
        elif rs_ratio < 100 and rs_momentum < 0:
            return "Lagging"
        else:  # rs_ratio >= 100 and rs_momentum < 0
            return "Weakening"

    def analyze_sector(
        self,
        ticker: str,
        ticker_prices: pd.DataFrame,
        benchmark_prices: pd.DataFrame,
        as_of_date: Optional[datetime] = None,
    ) -> Optional[RRGResult]:
        """
        Analyze a single sector and return RRG metrics.

        Args:
            ticker: Sector ticker symbol
            ticker_prices: DataFrame with 'close' column and datetime index
            benchmark_prices: DataFrame with 'close' column and datetime index
            as_of_date: Analysis date (default: latest available)

        Returns:
            RRGResult or None if insufficient data
        """
        if as_of_date is None:
            as_of_date = ticker_prices.index[-1]

        # Filter data up to as_of_date
        ticker_data = ticker_prices[ticker_prices.index <= as_of_date]['close']
        benchmark_data = benchmark_prices[benchmark_prices.index <= as_of_date]['close']

        # Need enough data for calculations
        min_required = self.rs_lookback_days + self.momentum_lookback_days
        if len(ticker_data) < min_required or len(benchmark_data) < min_required:
            return None

        # Calculate relative strength
        rs = self.calculate_relative_strength(ticker_data, benchmark_data)

        # Normalize to RS-Ratio
        rs_ratio = self.normalize_rs_to_ratio(rs)

        # Calculate momentum
        rs_momentum = self.calculate_rs_momentum(rs_ratio)

        # Get latest values
        try:
            latest_rs = rs.iloc[-1]
            latest_rs_ratio = rs_ratio.iloc[-1]
            latest_rs_momentum = rs_momentum.iloc[-1]
        except (IndexError, KeyError):
            return None

        # Handle NaN values
        if pd.isna(latest_rs_ratio) or pd.isna(latest_rs_momentum):
            return None

        # Classify quadrant
        quadrant = self.classify_quadrant(latest_rs_ratio, latest_rs_momentum)

        # Calculate 13-week returns
        lookback_idx = max(0, len(ticker_data) - self.rs_lookback_days)
        ticker_return = (ticker_data.iloc[-1] / ticker_data.iloc[lookback_idx] - 1) * 100
        benchmark_return = (benchmark_data.iloc[-1] / benchmark_data.iloc[lookback_idx] - 1) * 100

        return RRGResult(
            ticker=ticker,
            timestamp=as_of_date,
            benchmark=self.benchmark,
            raw_rs=latest_rs,
            rs_ratio=latest_rs_ratio,
            rs_momentum=latest_rs_momentum,
            quadrant=quadrant,
            ticker_price=ticker_data.iloc[-1],
            benchmark_price=benchmark_data.iloc[-1],
            ticker_return_13w=ticker_return,
            benchmark_return_13w=benchmark_return,
        )

    def analyze_all_sectors(
        self,
        price_data: Dict[str, pd.DataFrame],
        benchmark_data: pd.DataFrame,
        as_of_date: Optional[datetime] = None,
    ) -> List[RRGResult]:
        """
        Analyze all sectors and return RRG metrics.

        Args:
            price_data: Dict mapping ticker -> price DataFrame
            benchmark_data: Benchmark price DataFrame
            as_of_date: Analysis date (default: latest available)

        Returns:
            List of RRGResult objects
        """
        results = []

        for ticker in self.SECTOR_TICKERS:
            if ticker not in price_data:
                continue

            result = self.analyze_sector(
                ticker=ticker,
                ticker_prices=price_data[ticker],
                benchmark_prices=benchmark_data,
                as_of_date=as_of_date,
            )

            if result:
                results.append(result)

        return results

    def get_rotation_signal(self, results: List[RRGResult]) -> str:
        """
        Generate overall market rotation signal based on sector distribution.

        Args:
            results: List of RRGResult objects

        Returns:
            Signal: 'bullish', 'neutral', 'bearish', or 'defensive'
        """
        if not results:
            return "neutral"

        # Count sectors in each quadrant
        quadrant_counts = {"Leading": 0, "Improving": 0, "Lagging": 0, "Weakening": 0}
        for result in results:
            quadrant_counts[result.quadrant] += 1

        total = len(results)
        leading_pct = quadrant_counts["Leading"] / total
        improving_pct = quadrant_counts["Improving"] / total
        lagging_pct = quadrant_counts["Lagging"] / total
        weakening_pct = quadrant_counts["Weakening"] / total

        # Bullish: Many in Leading/Improving
        if (leading_pct + improving_pct) >= 0.6:
            return "bullish"

        # Bearish: Many in Lagging/Weakening
        elif (lagging_pct + weakening_pct) >= 0.6:
            return "bearish"

        # Defensive: Many in defensive sectors (XLU, XLP, XLV)
        defensive_tickers = {"XLU", "XLP", "XLV"}
        defensive_leading = sum(
            1 for r in results
            if r.ticker in defensive_tickers and r.quadrant == "Leading"
        )
        if defensive_leading >= 2:
            return "defensive"

        return "neutral"
