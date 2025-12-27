"""
Options data fetcher using yfinance.

Note: yfinance provides basic options data but may be less reliable than paid APIs.
For production, consider upgrading to Polygon.io or Tradier.
"""
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import numpy as np
import pandas as pd
import yfinance as yf


class OptionsFetcher:
    """
    Fetches options chain data from yfinance.

    Limitations:
    - Limited to stocks/ETFs with active options
    - May have data delays
    - IV may not be available for all options

    For production, upgrade to Polygon.io or Tradier API.
    """

    def __init__(self):
        """Initialize options fetcher."""
        pass

    def fetch_options_chain(
        self, ticker: str, expiration_date: Optional[datetime] = None
    ) -> Optional[Dict]:
        """
        Fetch options chain for a ticker.

        Args:
            ticker: Stock/ETF ticker
            expiration_date: Specific expiration (default: nearest)

        Returns:
            Dict with calls, puts, and underlying price or None if failed
        """
        try:
            stock = yf.Ticker(ticker)

            # Get current stock price
            info = stock.info
            current_price = info.get('currentPrice') or info.get('regularMarketPrice')

            if not current_price:
                # Fallback to history
                hist = stock.history(period="1d")
                if hist.empty:
                    return None
                current_price = hist['Close'].iloc[-1]

            # Get available expiration dates
            expirations = stock.options

            if not expirations:
                return None

            # Use nearest expiration if not specified
            if expiration_date:
                exp_str = expiration_date.strftime('%Y-%m-%d')
                if exp_str not in expirations:
                    exp_str = expirations[0]  # Fallback to nearest
            else:
                exp_str = expirations[0]  # Nearest expiration

            # Fetch options chain
            opt_chain = stock.option_chain(exp_str)
            calls = opt_chain.calls
            puts = opt_chain.puts

            return {
                "ticker": ticker,
                "underlying_price": current_price,
                "expiration": exp_str,
                "calls": calls,
                "puts": puts,
                "timestamp": datetime.utcnow(),
            }

        except Exception as e:
            print(f"Error fetching options for {ticker}: {e}")
            return None

    def extract_atm_iv(
        self, chain_data: Dict
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Extract ATM (at-the-money) implied volatility for calls and puts.

        Args:
            chain_data: Options chain data from fetch_options_chain

        Returns:
            Tuple of (atm_call_iv, atm_put_iv) or (None, None)
        """
        if not chain_data:
            return None, None

        underlying_price = chain_data["underlying_price"]
        calls = chain_data["calls"]
        puts = chain_data["puts"]

        # Find strikes closest to underlying price
        if calls.empty or puts.empty:
            return None, None

        # Get ATM strike (closest to current price)
        calls['strike_diff'] = abs(calls['strike'] - underlying_price)
        puts['strike_diff'] = abs(puts['strike'] - underlying_price)

        atm_call = calls.loc[calls['strike_diff'].idxmin()]
        atm_put = puts.loc[puts['strike_diff'].idxmin()]

        # Extract IV (impliedVolatility column)
        atm_call_iv = atm_call.get('impliedVolatility')
        atm_put_iv = atm_put.get('impliedVolatility')

        # Convert to percentage if needed
        if atm_call_iv and atm_call_iv < 1:
            atm_call_iv = atm_call_iv * 100
        if atm_put_iv and atm_put_iv < 1:
            atm_put_iv = atm_put_iv * 100

        return atm_call_iv, atm_put_iv

    def extract_otm_iv(
        self, chain_data: Dict, otm_pct: float = 0.05
    ) -> Tuple[Optional[float], Optional[float]]:
        """
        Extract OTM (out-of-the-money) average IV for calls and puts.

        Args:
            chain_data: Options chain data
            otm_pct: How far OTM to look (default: 5%)

        Returns:
            Tuple of (otm_call_iv, otm_put_iv)
        """
        if not chain_data:
            return None, None

        underlying_price = chain_data["underlying_price"]
        calls = chain_data["calls"]
        puts = chain_data["puts"]

        if calls.empty or puts.empty:
            return None, None

        # OTM calls: strikes above current price
        otm_call_strike = underlying_price * (1 + otm_pct)
        otm_calls = calls[calls['strike'] >= otm_call_strike]

        # OTM puts: strikes below current price
        otm_put_strike = underlying_price * (1 - otm_pct)
        otm_puts = puts[puts['strike'] <= otm_put_strike]

        # Get average IV
        otm_call_iv = None
        otm_put_iv = None

        if not otm_calls.empty and 'impliedVolatility' in otm_calls.columns:
            otm_call_iv = otm_calls['impliedVolatility'].mean()
            if otm_call_iv and otm_call_iv < 1:
                otm_call_iv = otm_call_iv * 100

        if not otm_puts.empty and 'impliedVolatility' in otm_puts.columns:
            otm_put_iv = otm_puts['impliedVolatility'].mean()
            if otm_put_iv and otm_put_iv < 1:
                otm_put_iv = otm_put_iv * 100

        return otm_call_iv, otm_put_iv

    def extract_volume_metrics(
        self, chain_data: Dict
    ) -> Dict[str, Optional[float]]:
        """
        Extract volume and open interest metrics.

        Args:
            chain_data: Options chain data

        Returns:
            Dict with volume and OI ratios
        """
        if not chain_data:
            return {
                "total_call_volume": None,
                "total_put_volume": None,
                "put_call_volume_ratio": None,
                "total_call_oi": None,
                "total_put_oi": None,
                "put_call_oi_ratio": None,
            }

        calls = chain_data["calls"]
        puts = chain_data["puts"]

        # Sum volumes
        total_call_volume = calls['volume'].sum() if 'volume' in calls else 0
        total_put_volume = puts['volume'].sum() if 'volume' in puts else 0

        # Sum open interest
        total_call_oi = calls['openInterest'].sum() if 'openInterest' in calls else 0
        total_put_oi = puts['openInterest'].sum() if 'openInterest' in puts else 0

        # Calculate ratios
        put_call_volume_ratio = None
        if total_call_volume > 0:
            put_call_volume_ratio = total_put_volume / total_call_volume

        put_call_oi_ratio = None
        if total_call_oi > 0:
            put_call_oi_ratio = total_put_oi / total_call_oi

        return {
            "total_call_volume": int(total_call_volume),
            "total_put_volume": int(total_put_volume),
            "put_call_volume_ratio": put_call_volume_ratio,
            "total_call_oi": int(total_call_oi),
            "total_put_oi": int(total_put_oi),
            "put_call_oi_ratio": put_call_oi_ratio,
        }

    def fetch_iv_for_ticker(self, ticker: str) -> Optional[Dict]:
        """
        Fetch and extract all IV metrics for a ticker.

        Args:
            ticker: Stock/ETF ticker

        Returns:
            Dict with all IV metrics or None
        """
        # Fetch options chain
        chain_data = self.fetch_options_chain(ticker)

        if not chain_data:
            return None

        # Extract ATM IV
        atm_call_iv, atm_put_iv = self.extract_atm_iv(chain_data)

        # Use average of ATM call/put as current IV
        if atm_call_iv and atm_put_iv:
            current_iv = (atm_call_iv + atm_put_iv) / 2
        elif atm_call_iv:
            current_iv = atm_call_iv
        elif atm_put_iv:
            current_iv = atm_put_iv
        else:
            return None  # No IV data available

        # Extract OTM IV
        otm_call_iv, otm_put_iv = self.extract_otm_iv(chain_data)

        # Extract volume metrics
        volume_metrics = self.extract_volume_metrics(chain_data)

        return {
            "ticker": ticker,
            "timestamp": chain_data["timestamp"],
            "underlying_price": chain_data["underlying_price"],
            "expiration": chain_data["expiration"],
            "current_iv": current_iv,
            "atm_call_iv": atm_call_iv,
            "atm_put_iv": atm_put_iv,
            "otm_call_iv": otm_call_iv,
            "otm_put_iv": otm_put_iv,
            **volume_metrics,
        }
