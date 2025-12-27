"""
Options Strategy Builder

Generates multi-leg options strategies based on market regime and signals.
"""
from dataclasses import dataclass
from datetime import datetime, timedelta
from enum import Enum
from typing import List, Optional

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from calculators.greeks import GreeksCalculator, OptionGreeks


class StrategyType(Enum):
    """Available strategy types"""
    IRON_CONDOR = "iron_condor"
    BUTTERFLY = "butterfly"
    CALENDAR_SPREAD = "calendar_spread"
    VERTICAL_SPREAD = "vertical_spread"
    STRADDLE = "straddle"
    STRANGLE = "strangle"


@dataclass
class OptionLeg:
    """Single option leg"""
    option_type: str  # "call" or "put"
    action: str  # "buy" or "sell"
    strike: float
    quantity: int
    expiry_date: datetime
    greeks: Optional[OptionGreeks] = None
    premium: float = 0.0


@dataclass
class OptionsStrategy:
    """Complete multi-leg options strategy"""
    strategy_type: str
    ticker: str
    legs: List[OptionLeg]
    total_delta: float
    total_gamma: float
    total_theta: float
    total_vega: float
    max_profit: float
    max_loss: float
    breakeven_points: List[float]
    net_credit: float
    confidence: float
    reasoning: List[str]


class StrategyBuilder:
    """
    Build options strategies based on market conditions.
    """

    def __init__(self, risk_free_rate: float = 0.05):
        self.greeks_calc = GreeksCalculator(risk_free_rate)

    def build_iron_condor(
        self,
        ticker: str,
        spot_price: float,
        volatility: float,
        days_to_expiry: int = 45,
        wing_width: float = 5.0,  # Distance between strikes
        spread_width: float = 10.0,  # Width of each spread
    ) -> OptionsStrategy:
        """
        Build an Iron Condor strategy.

        Sell OTM put, buy further OTM put, sell OTM call, buy further OTM call.
        Good for low volatility, range-bound markets.

        Args:
            ticker: Underlying ticker
            spot_price: Current stock price
            volatility: Implied volatility
            days_to_expiry: Days until expiration
            wing_width: Distance from spot to short strikes
            spread_width: Width of each vertical spread

        Returns:
            OptionsStrategy with 4 legs
        """
        expiry_date = datetime.now() + timedelta(days=days_to_expiry)
        time_to_expiry = days_to_expiry / 365.0

        # Define strikes
        short_put_strike = round(spot_price - wing_width, 1)
        long_put_strike = round(short_put_strike - spread_width, 1)
        short_call_strike = round(spot_price + wing_width, 1)
        long_call_strike = round(short_call_strike + spread_width, 1)

        # Calculate Greeks for each leg
        short_put_greeks = self.greeks_calc.calculate(
            spot_price, short_put_strike, time_to_expiry, volatility, "put"
        )
        long_put_greeks = self.greeks_calc.calculate(
            spot_price, long_put_strike, time_to_expiry, volatility, "put"
        )
        short_call_greeks = self.greeks_calc.calculate(
            spot_price, short_call_strike, time_to_expiry, volatility, "call"
        )
        long_call_greeks = self.greeks_calc.calculate(
            spot_price, long_call_strike, time_to_expiry, volatility, "call"
        )

        # Build legs
        legs = [
            OptionLeg(
                option_type="put",
                action="sell",
                strike=short_put_strike,
                quantity=1,
                expiry_date=expiry_date,
                greeks=short_put_greeks,
                premium=short_put_greeks.price,
            ),
            OptionLeg(
                option_type="put",
                action="buy",
                strike=long_put_strike,
                quantity=1,
                expiry_date=expiry_date,
                greeks=long_put_greeks,
                premium=-long_put_greeks.price,
            ),
            OptionLeg(
                option_type="call",
                action="sell",
                strike=short_call_strike,
                quantity=1,
                expiry_date=expiry_date,
                greeks=short_call_greeks,
                premium=short_call_greeks.price,
            ),
            OptionLeg(
                option_type="call",
                action="buy",
                strike=long_call_strike,
                quantity=1,
                expiry_date=expiry_date,
                greeks=long_call_greeks,
                premium=-long_call_greeks.price,
            ),
        ]

        # Calculate totals
        total_delta = (
            -short_put_greeks.delta + long_put_greeks.delta -
            short_call_greeks.delta + long_call_greeks.delta
        )
        total_gamma = (
            -short_put_greeks.gamma + long_put_greeks.gamma -
            short_call_greeks.gamma + long_call_greeks.gamma
        )
        total_theta = (
            -short_put_greeks.theta + long_put_greeks.theta -
            short_call_greeks.theta + long_call_greeks.theta
        )
        total_vega = (
            -short_put_greeks.vega + long_put_greeks.vega -
            short_call_greeks.vega + long_call_greeks.vega
        )

        net_credit = sum(leg.premium for leg in legs)
        max_profit = net_credit * 100  # Per contract
        max_loss = (spread_width - net_credit) * 100

        return OptionsStrategy(
            strategy_type="iron_condor",
            ticker=ticker,
            legs=legs,
            total_delta=round(total_delta, 4),
            total_gamma=round(total_gamma, 4),
            total_theta=round(total_theta, 4),
            total_vega=round(total_vega, 4),
            max_profit=round(max_profit, 2),
            max_loss=round(-max_loss, 2),
            breakeven_points=[
                round(short_put_strike - net_credit, 2),
                round(short_call_strike + net_credit, 2),
            ],
            net_credit=round(net_credit, 2),
            confidence=0.75,
            reasoning=[
                f"Selling {days_to_expiry}-day iron condor",
                f"Short strikes: ${short_put_strike} put, ${short_call_strike} call",
                f"Net credit: ${net_credit:.2f}",
                f"Profit range: ${short_put_strike:.1f} - ${short_call_strike:.1f}",
            ],
        )

    def build_calendar_spread(
        self,
        ticker: str,
        spot_price: float,
        volatility: float,
        near_dte: int = 30,
        far_dte: int = 60,
        strike_offset: float = 0.0,
    ) -> OptionsStrategy:
        """
        Build a Calendar Spread (also known as Time Spread).

        Sell near-term option, buy far-term option at same strike.
        Profits from time decay and volatility expansion.

        Args:
            ticker: Underlying ticker
            spot_price: Current stock price
            volatility: Implied volatility
            near_dte: Days to expiry for short option
            far_dte: Days to expiry for long option
            strike_offset: Offset from ATM (0 for ATM)

        Returns:
            OptionsStrategy with 2 legs
        """
        near_expiry = datetime.now() + timedelta(days=near_dte)
        far_expiry = datetime.now() + timedelta(days=far_dte)
        strike = round(spot_price + strike_offset, 1)

        near_greeks = self.greeks_calc.calculate(
            spot_price, strike, near_dte / 365.0, volatility, "call"
        )
        far_greeks = self.greeks_calc.calculate(
            spot_price, strike, far_dte / 365.0, volatility, "call"
        )

        legs = [
            OptionLeg(
                option_type="call",
                action="sell",
                strike=strike,
                quantity=1,
                expiry_date=near_expiry,
                greeks=near_greeks,
                premium=near_greeks.price,
            ),
            OptionLeg(
                option_type="call",
                action="buy",
                strike=strike,
                quantity=1,
                expiry_date=far_expiry,
                greeks=far_greeks,
                premium=-far_greeks.price,
            ),
        ]

        net_debit = -sum(leg.premium for leg in legs)
        total_delta = -near_greeks.delta + far_greeks.delta
        total_theta = -near_greeks.theta + far_greeks.theta

        return OptionsStrategy(
            strategy_type="calendar_spread",
            ticker=ticker,
            legs=legs,
            total_delta=round(total_delta, 4),
            total_gamma=round(-near_greeks.gamma + far_greeks.gamma, 4),
            total_theta=round(total_theta, 4),
            total_vega=round(-near_greeks.vega + far_greeks.vega, 4),
            max_profit=round(net_debit * 100 * 0.5, 2),  # Estimated
            max_loss=round(-net_debit * 100, 2),
            breakeven_points=[strike],
            net_credit=-net_debit,
            confidence=0.70,
            reasoning=[
                f"Calendar spread at ${strike} strike",
                f"Sell {near_dte}-day, buy {far_dte}-day",
                f"Net debit: ${net_debit:.2f}",
                "Profits from time decay acceleration",
            ],
        )

    def build_butterfly(
        self,
        ticker: str,
        spot_price: float,
        volatility: float,
        days_to_expiry: int = 45,
        wing_width: float = 5.0,
    ) -> OptionsStrategy:
        """
        Build a Butterfly Spread.

        Buy 1 ITM call, sell 2 ATM calls, buy 1 OTM call.
        Limited risk, limited profit strategy for low volatility.

        Args:
            ticker: Underlying ticker
            spot_price: Current stock price
            volatility: Implied volatility
            days_to_expiry: Days until expiration
            wing_width: Distance between strikes

        Returns:
            OptionsStrategy with 3 legs (4 options)
        """
        expiry_date = datetime.now() + timedelta(days=days_to_expiry)
        time_to_expiry = days_to_expiry / 365.0

        lower_strike = round(spot_price - wing_width, 1)
        middle_strike = round(spot_price, 1)
        upper_strike = round(spot_price + wing_width, 1)

        lower_greeks = self.greeks_calc.calculate(
            spot_price, lower_strike, time_to_expiry, volatility, "call"
        )
        middle_greeks = self.greeks_calc.calculate(
            spot_price, middle_strike, time_to_expiry, volatility, "call"
        )
        upper_greeks = self.greeks_calc.calculate(
            spot_price, upper_strike, time_to_expiry, volatility, "call"
        )

        legs = [
            OptionLeg(
                option_type="call",
                action="buy",
                strike=lower_strike,
                quantity=1,
                expiry_date=expiry_date,
                greeks=lower_greeks,
                premium=-lower_greeks.price,
            ),
            OptionLeg(
                option_type="call",
                action="sell",
                strike=middle_strike,
                quantity=2,
                expiry_date=expiry_date,
                greeks=middle_greeks,
                premium=middle_greeks.price * 2,
            ),
            OptionLeg(
                option_type="call",
                action="buy",
                strike=upper_strike,
                quantity=1,
                expiry_date=expiry_date,
                greeks=upper_greeks,
                premium=-upper_greeks.price,
            ),
        ]

        net_debit = -sum(leg.premium for leg in legs)
        total_delta = (
            lower_greeks.delta - 2 * middle_greeks.delta + upper_greeks.delta
        )

        return OptionsStrategy(
            strategy_type="butterfly",
            ticker=ticker,
            legs=legs,
            total_delta=round(total_delta, 4),
            total_gamma=round(
                lower_greeks.gamma - 2 * middle_greeks.gamma + upper_greeks.gamma, 4
            ),
            total_theta=round(
                lower_greeks.theta - 2 * middle_greeks.theta + upper_greeks.theta, 4
            ),
            total_vega=round(
                lower_greeks.vega - 2 * middle_greeks.vega + upper_greeks.vega, 4
            ),
            max_profit=round((wing_width - net_debit) * 100, 2),
            max_loss=round(-net_debit * 100, 2),
            breakeven_points=[
                round(lower_strike + net_debit, 2),
                round(upper_strike - net_debit, 2),
            ],
            net_credit=-net_debit,
            confidence=0.70,
            reasoning=[
                f"Butterfly centered at ${middle_strike}",
                f"Wings at ${lower_strike} and ${upper_strike}",
                f"Net debit: ${net_debit:.2f}",
                "Max profit if price stays near ATM",
            ],
        )

    def suggest_strategy(
        self,
        ticker: str,
        spot_price: float,
        volatility: float,
        regime: str,
        bias: str,
    ) -> OptionsStrategy:
        """
        Suggest best strategy based on market regime and bias.

        Args:
            ticker: Underlying ticker
            spot_price: Current price
            volatility: Implied volatility
            regime: Volatility regime (Low, Normal, Elevated, High)
            bias: Trading bias (bullish, neutral, bearish)

        Returns:
            Best strategy for current conditions
        """
        # Strategy selection logic based on regime
        if regime in ["Low", "Normal"] and bias == "neutral":
            # Low vol, neutral bias → Iron Condor
            return self.build_iron_condor(ticker, spot_price, volatility)

        elif regime == "Normal" and bias == "neutral":
            # Normal vol, expect expansion → Calendar Spread
            return self.build_calendar_spread(ticker, spot_price, volatility)

        elif regime in ["Low", "Normal"]:
            # Low/normal vol, directional view → Butterfly
            return self.build_butterfly(ticker, spot_price, volatility)

        else:
            # Default to iron condor
            return self.build_iron_condor(ticker, spot_price, volatility)
