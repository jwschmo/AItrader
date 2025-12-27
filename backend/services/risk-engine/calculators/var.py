"""
Value at Risk (VaR) Calculator

Calculates portfolio VaR using Historical Simulation and Parametric methods.
"""
from dataclasses import dataclass
from typing import List, Optional

import numpy as np
from scipy import stats


@dataclass
class Position:
    """Portfolio position"""
    ticker: str
    quantity: int
    current_price: float
    delta: float = 1.0  # 1.0 for stock, option delta for options
    gamma: float = 0.0
    vega: float = 0.0
    theta: float = 0.0


@dataclass
class VaRResult:
    """VaR calculation result"""
    var_1day_95: float
    var_1day_99: float
    var_10day_95: float
    var_10day_99: float
    expected_shortfall_95: float  # CVaR/ES
    portfolio_value: float
    method: str


class VaRCalculator:
    """
    Calculate Value at Risk for options portfolio.
    """

    def calculate_parametric_var(
        self,
        portfolio_value: float,
        portfolio_volatility: float,
        confidence_level: float = 0.95,
        time_horizon_days: int = 1,
    ) -> float:
        """
        Calculate VaR using parametric (variance-covariance) method.

        Assumes normal distribution of returns.

        Args:
            portfolio_value: Total portfolio value
            portfolio_volatility: Annualized portfolio volatility
            confidence_level: Confidence level (e.g., 0.95 for 95%)
            time_horizon_days: Time horizon in days

        Returns:
            VaR in dollars
        """
        # Convert annual vol to daily vol
        daily_vol = portfolio_volatility / np.sqrt(252)

        # Scale to time horizon
        horizon_vol = daily_vol * np.sqrt(time_horizon_days)

        # Z-score for confidence level
        z_score = stats.norm.ppf(1 - confidence_level)

        # VaR = Portfolio Value * Z-score * Volatility
        var = portfolio_value * abs(z_score) * horizon_vol

        return round(var, 2)

    def calculate_historical_var(
        self,
        returns: List[float],
        portfolio_value: float,
        confidence_level: float = 0.95,
    ) -> float:
        """
        Calculate VaR using historical simulation method.

        Args:
            returns: Historical returns (daily)
            portfolio_value: Current portfolio value
            confidence_level: Confidence level

        Returns:
            VaR in dollars
        """
        if not returns:
            return 0.0

        returns_array = np.array(returns)

        # Find percentile
        percentile = (1 - confidence_level) * 100
        var_return = np.percentile(returns_array, percentile)

        # Convert to dollar VaR
        var = portfolio_value * abs(var_return)

        return round(var, 2)

    def calculate_expected_shortfall(
        self,
        returns: List[float],
        portfolio_value: float,
        confidence_level: float = 0.95,
    ) -> float:
        """
        Calculate Expected Shortfall (CVaR) - average loss beyond VaR.

        Args:
            returns: Historical returns
            portfolio_value: Portfolio value
            confidence_level: Confidence level

        Returns:
            Expected Shortfall in dollars
        """
        if not returns:
            return 0.0

        returns_array = np.array(returns)

        # Find VaR threshold
        percentile = (1 - confidence_level) * 100
        var_threshold = np.percentile(returns_array, percentile)

        # Expected Shortfall = average of returns below VaR
        tail_returns = returns_array[returns_array <= var_threshold]

        if len(tail_returns) == 0:
            return 0.0

        es_return = np.mean(tail_returns)
        es = portfolio_value * abs(es_return)

        return round(es, 2)

    def calculate_portfolio_var(
        self,
        positions: List[Position],
        portfolio_volatility: float = 0.15,
        historical_returns: Optional[List[float]] = None,
    ) -> VaRResult:
        """
        Calculate comprehensive VaR metrics for portfolio.

        Args:
            positions: List of portfolio positions
            portfolio_volatility: Estimated portfolio volatility
            historical_returns: Historical returns for historical VaR

        Returns:
            VaRResult with multiple metrics
        """
        # Calculate portfolio value
        portfolio_value = sum(p.quantity * p.current_price * p.delta for p in positions)

        # Parametric VaR
        var_1day_95 = self.calculate_parametric_var(
            portfolio_value, portfolio_volatility, 0.95, 1
        )
        var_1day_99 = self.calculate_parametric_var(
            portfolio_value, portfolio_volatility, 0.99, 1
        )
        var_10day_95 = self.calculate_parametric_var(
            portfolio_value, portfolio_volatility, 0.95, 10
        )
        var_10day_99 = self.calculate_parametric_var(
            portfolio_value, portfolio_volatility, 0.99, 10
        )

        # Expected Shortfall
        if historical_returns:
            es_95 = self.calculate_expected_shortfall(
                historical_returns, portfolio_value, 0.95
            )
        else:
            # Estimate ES as 1.3x VaR for normal distribution
            es_95 = var_1day_95 * 1.3

        return VaRResult(
            var_1day_95=var_1day_95,
            var_1day_99=var_1day_99,
            var_10day_95=var_10day_95,
            var_10day_99=var_10day_99,
            expected_shortfall_95=round(es_95, 2),
            portfolio_value=round(portfolio_value, 2),
            method="parametric",
        )


class ExposureCalculator:
    """
    Calculate portfolio Greeks exposure.
    """

    def calculate_portfolio_greeks(self, positions: List[Position]) -> dict:
        """
        Calculate total portfolio Greeks.

        Args:
            positions: List of positions

        Returns:
            Dictionary with total Greeks
        """
        total_delta = sum(p.quantity * p.delta * p.current_price for p in positions)
        total_gamma = sum(p.quantity * p.gamma * p.current_price for p in positions)
        total_vega = sum(p.quantity * p.vega for p in positions)
        total_theta = sum(p.quantity * p.theta for p in positions)

        portfolio_value = sum(p.quantity * p.current_price for p in positions)

        return {
            "total_delta": round(total_delta, 2),
            "total_gamma": round(total_gamma, 4),
            "total_vega": round(total_vega, 2),
            "total_theta": round(total_theta, 2),
            "portfolio_value": round(portfolio_value, 2),
            "delta_percent": round((total_delta / portfolio_value * 100) if portfolio_value > 0 else 0, 2),
        }
