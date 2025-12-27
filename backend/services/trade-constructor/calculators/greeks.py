"""
Black-Scholes Greeks Calculator
"""
import math
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

import numpy as np
from scipy.stats import norm


@dataclass
class OptionGreeks:
    """Option Greeks container"""
    delta: float
    gamma: float
    theta: float
    vega: float
    rho: float
    price: float


class GreeksCalculator:
    """
    Calculate Black-Scholes option Greeks and prices.
    """

    def __init__(self, risk_free_rate: float = 0.05):
        """
        Initialize calculator.

        Args:
            risk_free_rate: Annual risk-free rate (default 5%)
        """
        self.risk_free_rate = risk_free_rate

    def calculate(
        self,
        spot_price: float,
        strike_price: float,
        time_to_expiry: float,  # In years
        volatility: float,  # Annualized implied volatility
        option_type: str = "call",  # "call" or "put"
    ) -> OptionGreeks:
        """
        Calculate option price and Greeks using Black-Scholes model.

        Args:
            spot_price: Current underlying price
            strike_price: Option strike price
            time_to_expiry: Time to expiration in years
            volatility: Implied volatility (annualized, e.g., 0.20 for 20%)
            option_type: "call" or "put"

        Returns:
            OptionGreeks with price and all Greeks
        """
        # Handle edge cases
        if time_to_expiry <= 0:
            # Option expired
            if option_type == "call":
                price = max(0, spot_price - strike_price)
            else:
                price = max(0, strike_price - spot_price)

            return OptionGreeks(
                delta=1.0 if price > 0 else 0.0,
                gamma=0.0,
                theta=0.0,
                vega=0.0,
                rho=0.0,
                price=price,
            )

        # Calculate d1 and d2
        d1 = (math.log(spot_price / strike_price) +
              (self.risk_free_rate + 0.5 * volatility ** 2) * time_to_expiry) / \
             (volatility * math.sqrt(time_to_expiry))

        d2 = d1 - volatility * math.sqrt(time_to_expiry)

        # Standard normal CDF and PDF
        N_d1 = norm.cdf(d1)
        N_d2 = norm.cdf(d2)
        n_d1 = norm.pdf(d1)

        # Discount factor
        discount = math.exp(-self.risk_free_rate * time_to_expiry)

        if option_type == "call":
            # Call option price
            price = spot_price * N_d1 - strike_price * discount * N_d2

            # Call delta
            delta = N_d1

            # Call theta (per day)
            theta = (-(spot_price * n_d1 * volatility) / (2 * math.sqrt(time_to_expiry)) -
                    self.risk_free_rate * strike_price * discount * N_d2) / 365

            # Call rho
            rho = strike_price * time_to_expiry * discount * N_d2 / 100

        else:  # put
            # Put option price
            price = strike_price * discount * norm.cdf(-d2) - spot_price * norm.cdf(-d1)

            # Put delta
            delta = N_d1 - 1

            # Put theta (per day)
            theta = (-(spot_price * n_d1 * volatility) / (2 * math.sqrt(time_to_expiry)) +
                    self.risk_free_rate * strike_price * discount * norm.cdf(-d2)) / 365

            # Put rho
            rho = -strike_price * time_to_expiry * discount * norm.cdf(-d2) / 100

        # Gamma (same for call and put)
        gamma = n_d1 / (spot_price * volatility * math.sqrt(time_to_expiry))

        # Vega (same for call and put, per 1% change in volatility)
        vega = spot_price * n_d1 * math.sqrt(time_to_expiry) / 100

        return OptionGreeks(
            delta=round(delta, 4),
            gamma=round(gamma, 4),
            theta=round(theta, 4),
            vega=round(vega, 4),
            rho=round(rho, 4),
            price=round(price, 2),
        )

    def days_to_expiry(self, expiry_date: datetime) -> float:
        """
        Calculate time to expiry in years.

        Args:
            expiry_date: Option expiration date

        Returns:
            Time to expiry in years
        """
        now = datetime.now()
        delta = expiry_date - now
        return max(0, delta.total_seconds() / (365.25 * 24 * 3600))
