"""
VIX Complex Analyzer

Analyzes VIX, VVIX, VIX9D, VIX3M and classifies volatility regime.
"""
from datetime import datetime
from enum import Enum
from typing import Optional

from pydantic import BaseModel

from shared.config import settings


class RegimeType(str, Enum):
    """Volatility regime types."""

    COMPLACENT = "Complacent"
    NORMAL = "Normal"
    ELEVATED = "Elevated"
    CRISIS = "Crisis"


class TermStructure(str, Enum):
    """VIX term structure types."""

    CONTANGO = "Contango"
    BACKWARDATION = "Backwardation"
    FLAT = "Flat"


class VIXAnalysis(BaseModel):
    """VIX complex analysis result."""

    # Raw Data
    vix: float
    vvix: Optional[float]
    vix9d: Optional[float]
    vix3m: Optional[float]
    spy_realized_vol: Optional[float]

    # Calculated Metrics
    regime: RegimeType
    regime_score: float
    term_structure: TermStructure
    term_spread: Optional[float]  # VIX3M - VIX
    vrp: Optional[float]  # Volatility Risk Premium
    vix_vvix_ratio: Optional[float]

    # Change Metrics
    vix_change_1d: Optional[float]
    vix_change_5d: Optional[float]
    vix_change_20d: Optional[float]

    # Metadata
    timestamp: datetime
    confidence: float  # 0-1 confidence score


class VIXAnalyzer:
    """
    Analyzer for VIX complex data and volatility regime classification.
    """

    def __init__(self):
        # Regime thresholds from settings
        self.complacent_threshold = settings.vix_complacent_threshold
        self.normal_min = settings.vix_normal_min
        self.normal_max = settings.vix_normal_max
        self.elevated_min = settings.vix_elevated_min
        self.elevated_max = settings.vix_elevated_max
        self.crisis_threshold = settings.vix_crisis_threshold

    def analyze(
        self,
        vix: float,
        vvix: Optional[float] = None,
        vix9d: Optional[float] = None,
        vix3m: Optional[float] = None,
        spy_realized_vol: Optional[float] = None,
        vix_history: Optional[list] = None,
    ) -> VIXAnalysis:
        """
        Perform comprehensive VIX analysis and regime classification.

        Args:
            vix: Current VIX value
            vvix: Current VVIX value
            vix9d: Short-term VIX (9-day)
            vix3m: Mid-term VIX (3-month)
            spy_realized_vol: SPY realized volatility
            vix_history: Historical VIX values for change calculations

        Returns:
            VIXAnalysis object with complete analysis
        """
        # Classify regime
        regime, regime_score = self._classify_regime(vix, vvix, vix3m)

        # Analyze term structure
        term_structure, term_spread = self._analyze_term_structure(vix, vix3m)

        # Calculate VRP
        vrp = self._calculate_vrp(vix, spy_realized_vol)

        # VIX/VVIX ratio
        vix_vvix_ratio = vix / vvix if vvix and vvix > 0 else None

        # Calculate changes
        vix_change_1d, vix_change_5d, vix_change_20d = self._calculate_changes(
            vix, vix_history
        )

        # Confidence score
        confidence = self._calculate_confidence(vix, vvix, vix3m, spy_realized_vol)

        return VIXAnalysis(
            vix=vix,
            vvix=vvix,
            vix9d=vix9d,
            vix3m=vix3m,
            spy_realized_vol=spy_realized_vol,
            regime=regime,
            regime_score=regime_score,
            term_structure=term_structure,
            term_spread=term_spread,
            vrp=vrp,
            vix_vvix_ratio=vix_vvix_ratio,
            vix_change_1d=vix_change_1d,
            vix_change_5d=vix_change_5d,
            vix_change_20d=vix_change_20d,
            timestamp=datetime.utcnow(),
            confidence=confidence,
        )

    def _classify_regime(
        self, vix: float, vvix: Optional[float], vix3m: Optional[float]
    ) -> tuple[RegimeType, float]:
        """
        Classify volatility regime based on VIX level and other factors.

        Args:
            vix: Current VIX value
            vvix: Current VVIX value
            vix3m: Current VIX3M value

        Returns:
            Tuple of (RegimeType, regime_score)
        """
        # Base classification on VIX level
        if vix < self.complacent_threshold:
            regime = RegimeType.COMPLACENT
            # Score: 0-25 (lower VIX = lower score)
            regime_score = (vix / self.complacent_threshold) * 25
        elif self.normal_min <= vix < self.normal_max:
            regime = RegimeType.NORMAL
            # Score: 25-50
            normalized = (vix - self.normal_min) / (self.normal_max - self.normal_min)
            regime_score = 25 + (normalized * 25)
        elif self.elevated_min <= vix < self.crisis_threshold:
            regime = RegimeType.ELEVATED
            # Score: 50-75
            normalized = (vix - self.elevated_min) / (self.crisis_threshold - self.elevated_min)
            regime_score = 50 + (normalized * 25)
        else:  # vix >= crisis_threshold
            regime = RegimeType.CRISIS
            # Score: 75-100
            excess = min(vix - self.crisis_threshold, 50)  # Cap at +50
            regime_score = 75 + (excess / 50) * 25

        # Adjust based on VVIX (volatility of volatility)
        if vvix:
            if vvix > 130:  # High vol of vol = more uncertain/elevated
                regime_score += 5
            elif vvix < 80:  # Low vol of vol = more stable
                regime_score -= 5

        # Adjust based on term structure
        if vix3m and vix > 0:
            term_ratio = vix3m / vix
            if term_ratio < 0.9:  # Steep backwardation = more stress
                regime_score += 5
            elif term_ratio > 1.2:  # Steep contango = more complacent
                regime_score -= 5

        # Clamp regime_score to [0, 100]
        regime_score = max(0, min(100, regime_score))

        return regime, regime_score

    def _analyze_term_structure(
        self, vix: float, vix3m: Optional[float]
    ) -> tuple[TermStructure, Optional[float]]:
        """
        Analyze VIX term structure.

        Args:
            vix: Current VIX
            vix3m: 3-month VIX

        Returns:
            Tuple of (TermStructure, term_spread)
        """
        if not vix3m:
            return TermStructure.FLAT, None

        term_spread = vix3m - vix

        if term_spread > 2:
            return TermStructure.CONTANGO, term_spread
        elif term_spread < -2:
            return TermStructure.BACKWARDATION, term_spread
        else:
            return TermStructure.FLAT, term_spread

    def _calculate_vrp(
        self, vix: float, spy_realized_vol: Optional[float]
    ) -> Optional[float]:
        """
        Calculate Volatility Risk Premium (IV - RV).

        Args:
            vix: Current VIX (implied volatility)
            spy_realized_vol: Realized volatility of SPY

        Returns:
            VRP value or None
        """
        if spy_realized_vol is None:
            return None

        return vix - spy_realized_vol

    def _calculate_changes(
        self, current_vix: float, vix_history: Optional[list]
    ) -> tuple[Optional[float], Optional[float], Optional[float]]:
        """
        Calculate VIX changes over different periods.

        Args:
            current_vix: Current VIX value
            vix_history: List of historical VIX values (most recent first)

        Returns:
            Tuple of (1d_change, 5d_change, 20d_change)
        """
        if not vix_history or len(vix_history) == 0:
            return None, None, None

        vix_change_1d = current_vix - vix_history[0] if len(vix_history) >= 1 else None
        vix_change_5d = current_vix - vix_history[4] if len(vix_history) >= 5 else None
        vix_change_20d = current_vix - vix_history[19] if len(vix_history) >= 20 else None

        return vix_change_1d, vix_change_5d, vix_change_20d

    def _calculate_confidence(
        self,
        vix: float,
        vvix: Optional[float],
        vix3m: Optional[float],
        spy_realized_vol: Optional[float],
    ) -> float:
        """
        Calculate confidence score for the analysis based on data availability.

        Args:
            vix: VIX value
            vvix: VVIX value
            vix3m: VIX3M value
            spy_realized_vol: Realized volatility

        Returns:
            Confidence score (0-1)
        """
        confidence = 0.5  # Base confidence with only VIX

        if vvix:
            confidence += 0.15
        if vix3m:
            confidence += 0.15
        if spy_realized_vol:
            confidence += 0.20

        return min(1.0, confidence)

    def get_trading_signal(self, analysis: VIXAnalysis) -> dict:
        """
        Generate trading signal based on VIX analysis.

        Args:
            analysis: VIXAnalysis object

        Returns:
            Trading signal dictionary
        """
        signal = {
            "regime": analysis.regime.value,
            "bias": "neutral",
            "strategy_preference": [],
            "reasoning": [],
        }

        # Complacent regime
        if analysis.regime == RegimeType.COMPLACENT:
            signal["bias"] = "sell_volatility"
            signal["strategy_preference"] = ["iron_condor", "credit_spread", "short_strangle"]
            signal["reasoning"].append(f"VIX at {analysis.vix:.1f} (complacent)")

            if analysis.vrp and analysis.vrp > 3:
                signal["reasoning"].append(f"VRP at {analysis.vrp:.1f} (premium rich)")

        # Normal regime
        elif analysis.regime == RegimeType.NORMAL:
            signal["bias"] = "neutral"
            signal["strategy_preference"] = ["iron_condor", "calendar_spread"]
            signal["reasoning"].append(f"VIX at {analysis.vix:.1f} (normal range)")

        # Elevated regime
        elif analysis.regime == RegimeType.ELEVATED:
            signal["bias"] = "buy_volatility"
            signal["strategy_preference"] = ["long_straddle", "debit_spread"]
            signal["reasoning"].append(f"VIX at {analysis.vix:.1f} (elevated)")

            if analysis.term_structure == TermStructure.BACKWARDATION:
                signal["reasoning"].append("Term structure in backwardation (stress)")

        # Crisis regime
        elif analysis.regime == RegimeType.CRISIS:
            signal["bias"] = "defensive"
            signal["strategy_preference"] = ["cash", "protective_puts"]
            signal["reasoning"].append(f"VIX at {analysis.vix:.1f} (crisis mode)")
            signal["reasoning"].append("Reduce exposure, protect capital")

        # Add term structure context
        if analysis.term_structure == TermStructure.CONTANGO and analysis.term_spread:
            signal["reasoning"].append(
                f"Term structure: Contango ({analysis.term_spread:.1f} points)"
            )
        elif analysis.term_structure == TermStructure.BACKWARDATION and analysis.term_spread:
            signal["reasoning"].append(
                f"Term structure: Backwardation ({analysis.term_spread:.1f} points)"
            )

        return signal
