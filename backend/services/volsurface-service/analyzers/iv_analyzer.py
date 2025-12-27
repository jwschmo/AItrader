"""
IV (Implied Volatility) Analyzer

Calculates IV Rank, Put-Call Skew, and generates trading signals.

Key Metrics:
- IV Rank: Current IV's percentile rank over 52 weeks (0-100)
- Put-Call Skew: Difference between OTM put and call implied volatility
- IV-HV Spread: Implied volatility vs Historical volatility
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


@dataclass
class IVRankResult:
    """Result of IV Rank analysis for a single ticker."""

    ticker: str
    timestamp: datetime

    # Current IV
    current_iv: float
    iv_percentile: float  # 0-100 percentile rank

    # 52-week range
    iv_52w_high: float
    iv_52w_low: float
    iv_mean: float
    iv_std: float

    # Historical volatility comparison
    hv_20d: Optional[float]
    iv_hv_diff: Optional[float]

    # Put-Call Skew
    put_call_skew: Optional[float]
    skew_direction: str  # put_heavy, call_heavy, neutral

    # Volume metrics
    put_call_volume_ratio: Optional[float]
    put_call_oi_ratio: Optional[float]

    # Trading signal
    vol_signal: str  # sell_premium, buy_premium, neutral
    confidence: float  # 0-1


class IVAnalyzer:
    """
    Analyzes implied volatility metrics for options trading.

    Standard Parameters:
    - IV Rank Lookback: 52 weeks (252 trading days)
    - HV Calculation: 20 days
    - High IV Rank Threshold: 70 (sell premium)
    - Low IV Rank Threshold: 30 (buy premium)
    """

    def __init__(
        self,
        iv_rank_lookback_days: int = 252,  # 52 weeks
        hv_lookback_days: int = 20,
        high_iv_threshold: float = 70.0,
        low_iv_threshold: float = 30.0,
    ):
        """
        Initialize IV analyzer.

        Args:
            iv_rank_lookback_days: Days for IV rank calculation
            hv_lookback_days: Days for historical volatility
            high_iv_threshold: IV rank above this → sell premium
            low_iv_threshold: IV rank below this → buy premium
        """
        self.iv_rank_lookback_days = iv_rank_lookback_days
        self.hv_lookback_days = hv_lookback_days
        self.high_iv_threshold = high_iv_threshold
        self.low_iv_threshold = low_iv_threshold

    def calculate_iv_rank(
        self,
        current_iv: float,
        historical_iv: pd.Series,
    ) -> float:
        """
        Calculate IV Rank (percentile ranking of current IV).

        IV Rank = (Current IV - Min IV) / (Max IV - Min IV) * 100

        Args:
            current_iv: Current implied volatility
            historical_iv: Time series of historical IV values

        Returns:
            IV percentile rank (0-100)
        """
        if len(historical_iv) < 20:
            # Not enough data for reliable IV rank
            return 50.0  # Neutral

        iv_min = historical_iv.min()
        iv_max = historical_iv.max()

        if iv_max == iv_min:
            return 50.0  # No variation in IV

        iv_rank = ((current_iv - iv_min) / (iv_max - iv_min)) * 100
        return np.clip(iv_rank, 0, 100)

    def calculate_historical_volatility(
        self,
        prices: pd.Series,
        window: Optional[int] = None,
    ) -> float:
        """
        Calculate historical volatility from price returns.

        HV = StdDev(log returns) * sqrt(252)

        Args:
            prices: Time series of closing prices
            window: Days to calculate over (default: use class default)

        Returns:
            Annualized historical volatility (%)
        """
        if window is None:
            window = self.hv_lookback_days

        if len(prices) < window:
            return None

        # Use last 'window' days
        recent_prices = prices.tail(window)

        # Calculate log returns
        log_returns = np.log(recent_prices / recent_prices.shift(1))

        # Remove NaN
        log_returns = log_returns.dropna()

        if len(log_returns) < 2:
            return None

        # Annualize volatility
        hv = log_returns.std() * np.sqrt(252) * 100  # Convert to percentage

        return hv

    def calculate_put_call_skew(
        self,
        otm_put_iv: float,
        otm_call_iv: float,
    ) -> tuple[float, str]:
        """
        Calculate put-call skew.

        Skew = OTM Put IV - OTM Call IV

        Positive skew = Put-heavy (fear, downside protection expensive)
        Negative skew = Call-heavy (greed, upside bets expensive)

        Args:
            otm_put_iv: Out-of-the-money put implied volatility
            otm_call_iv: Out-of-the-money call implied volatility

        Returns:
            Tuple of (skew value, direction)
        """
        skew = otm_put_iv - otm_call_iv

        # Classify skew direction
        if skew > 2.0:  # Significant put premium
            direction = "put_heavy"
        elif skew < -2.0:  # Significant call premium
            direction = "call_heavy"
        else:
            direction = "neutral"

        return skew, direction

    def generate_trading_signal(
        self,
        iv_rank: float,
        iv_hv_diff: Optional[float],
        skew_direction: str,
    ) -> tuple[str, float]:
        """
        Generate trading signal based on IV metrics.

        Rules:
        - High IV Rank (>70) + IV > HV → Sell Premium (iron condor, credit spreads)
        - Low IV Rank (<30) + IV < HV → Buy Premium (debit spreads, long straddle)
        - Mid IV Rank → Neutral (wait for better setup)

        Args:
            iv_rank: Current IV percentile rank
            iv_hv_diff: IV - HV difference
            skew_direction: Put-heavy, call-heavy, or neutral

        Returns:
            Tuple of (signal, confidence)
        """
        signal = "neutral"
        confidence = 0.5

        # High IV Rank → Sell Premium
        if iv_rank >= self.high_iv_threshold:
            signal = "sell_premium"

            # Confidence based on how extreme
            if iv_rank >= 90:
                confidence = 0.9
            elif iv_rank >= 80:
                confidence = 0.8
            else:
                confidence = 0.7

            # Boost confidence if IV >> HV
            if iv_hv_diff and iv_hv_diff > 5.0:
                confidence = min(1.0, confidence + 0.1)

        # Low IV Rank → Buy Premium
        elif iv_rank <= self.low_iv_threshold:
            signal = "buy_premium"

            # Confidence based on how low
            if iv_rank <= 10:
                confidence = 0.9
            elif iv_rank <= 20:
                confidence = 0.8
            else:
                confidence = 0.7

            # Boost confidence if IV << HV
            if iv_hv_diff and iv_hv_diff < -5.0:
                confidence = min(1.0, confidence + 0.1)

        # Mid-range → Neutral (wait)
        else:
            signal = "neutral"
            confidence = 0.5

        return signal, confidence

    def analyze(
        self,
        ticker: str,
        current_iv: float,
        historical_iv: pd.Series,
        prices: pd.Series,
        otm_put_iv: Optional[float] = None,
        otm_call_iv: Optional[float] = None,
        put_call_volume_ratio: Optional[float] = None,
        put_call_oi_ratio: Optional[float] = None,
        as_of_date: Optional[datetime] = None,
    ) -> Optional[IVRankResult]:
        """
        Perform complete IV analysis for a ticker.

        Args:
            ticker: Stock/ETF ticker
            current_iv: Current ATM implied volatility
            historical_iv: Time series of historical IV
            prices: Time series of closing prices (for HV calculation)
            otm_put_iv: Out-of-the-money put IV
            otm_call_iv: Out-of-the-money call IV
            put_call_volume_ratio: Put volume / Call volume
            put_call_oi_ratio: Put OI / Call OI
            as_of_date: Analysis date

        Returns:
            IVRankResult or None if insufficient data
        """
        if as_of_date is None:
            as_of_date = datetime.utcnow()

        # Calculate IV Rank
        iv_rank = self.calculate_iv_rank(current_iv, historical_iv)

        # Calculate 52-week IV statistics
        iv_52w_high = historical_iv.max()
        iv_52w_low = historical_iv.min()
        iv_mean = historical_iv.mean()
        iv_std = historical_iv.std()

        # Calculate Historical Volatility
        hv_20d = self.calculate_historical_volatility(prices)

        # IV-HV Difference
        iv_hv_diff = current_iv - hv_20d if hv_20d else None

        # Put-Call Skew
        put_call_skew = None
        skew_direction = "neutral"

        if otm_put_iv and otm_call_iv:
            put_call_skew, skew_direction = self.calculate_put_call_skew(
                otm_put_iv, otm_call_iv
            )

        # Generate Trading Signal
        vol_signal, confidence = self.generate_trading_signal(
            iv_rank, iv_hv_diff, skew_direction
        )

        return IVRankResult(
            ticker=ticker,
            timestamp=as_of_date,
            current_iv=current_iv,
            iv_percentile=iv_rank,
            iv_52w_high=iv_52w_high,
            iv_52w_low=iv_52w_low,
            iv_mean=iv_mean,
            iv_std=iv_std,
            hv_20d=hv_20d,
            iv_hv_diff=iv_hv_diff,
            put_call_skew=put_call_skew,
            skew_direction=skew_direction,
            put_call_volume_ratio=put_call_volume_ratio,
            put_call_oi_ratio=put_call_oi_ratio,
            vol_signal=vol_signal,
            confidence=confidence,
        )

    def get_recommended_strategy(
        self,
        vol_signal: str,
        skew_direction: str,
        iv_rank: float,
    ) -> str:
        """
        Recommend options strategy based on vol metrics.

        Args:
            vol_signal: sell_premium, buy_premium, or neutral
            skew_direction: put_heavy, call_heavy, or neutral
            iv_rank: IV percentile rank

        Returns:
            Strategy recommendation
        """
        if vol_signal == "sell_premium":
            # High IV → Sell strategies
            if iv_rank >= 80:
                return "iron_condor"  # High prob, defined risk
            elif skew_direction == "put_heavy":
                return "put_credit_spread"  # Sell expensive puts
            elif skew_direction == "call_heavy":
                return "call_credit_spread"  # Sell expensive calls
            else:
                return "short_strangle"  # Neutral market

        elif vol_signal == "buy_premium":
            # Low IV → Buy strategies
            if iv_rank <= 20:
                return "long_straddle"  # Expecting big move
            elif skew_direction == "put_heavy":
                return "call_debit_spread"  # Cheap calls, expect rally
            elif skew_direction == "call_heavy":
                return "put_debit_spread"  # Cheap puts, expect drop
            else:
                return "calendar_spread"  # Volatility expansion play

        else:
            # Neutral → Wait or use neutral strategies
            return "calendar_spread"
