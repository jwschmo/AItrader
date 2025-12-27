"""
Yahoo Finance data fetcher (free tier).
"""
from datetime import datetime
from typing import List, Optional

import yfinance as yf

from .base import FetcherBase, OHLCVData


class YFinanceFetcher(FetcherBase):
    """
    Fetch market data from Yahoo Finance (free).
    """

    def __init__(self):
        super().__init__(api_key=None)
        self.source_name = "yfinance"

    async def fetch_daily_prices(
        self, ticker: str, start_date: datetime, end_date: datetime
    ) -> List[OHLCVData]:
        """
        Fetch daily OHLCV data from Yahoo Finance.

        Args:
            ticker: Stock/ETF ticker symbol
            start_date: Start date
            end_date: End date

        Returns:
            List of OHLCV data points
        """
        ticker = self._validate_ticker(ticker)
        self._validate_dates(start_date, end_date)

        try:
            # Fetch data using yfinance
            stock = yf.Ticker(ticker)
            df = stock.history(start=start_date, end=end_date, interval="1d")

            if df.empty:
                return []

            # Convert to OHLCVData objects
            results = []
            for timestamp, row in df.iterrows():
                # Convert to timezone-naive datetime
                dt = timestamp.to_pydatetime()
                if dt.tzinfo is not None:
                    dt = dt.replace(tzinfo=None)

                results.append(
                    OHLCVData(
                        ticker=ticker,
                        timestamp=dt,
                        open=float(row["Open"]),
                        high=float(row["High"]),
                        low=float(row["Low"]),
                        close=float(row["Close"]),
                        volume=float(row["Volume"]),
                        adjusted_close=float(row["Close"]),  # yfinance adjusts by default
                    )
                )

            return results

        except Exception as e:
            print(f"Error fetching data from Yahoo Finance for {ticker}: {e}")
            return []

    async def fetch_latest_price(self, ticker: str) -> Optional[OHLCVData]:
        """
        Fetch latest price from Yahoo Finance.

        Args:
            ticker: Stock/ETF ticker symbol

        Returns:
            Latest OHLCV data or None
        """
        ticker = self._validate_ticker(ticker)

        try:
            stock = yf.Ticker(ticker)
            df = stock.history(period="1d", interval="1m")

            if df.empty:
                return None

            # Get the latest row
            latest = df.iloc[-1]
            timestamp = df.index[-1].to_pydatetime()

            # Convert to timezone-naive datetime
            if timestamp.tzinfo is not None:
                timestamp = timestamp.replace(tzinfo=None)

            return OHLCVData(
                ticker=ticker,
                timestamp=timestamp,
                open=float(latest["Open"]),
                high=float(latest["High"]),
                low=float(latest["Low"]),
                close=float(latest["Close"]),
                volume=float(latest["Volume"]),
                adjusted_close=float(latest["Close"]),
            )

        except Exception as e:
            print(f"Error fetching latest price from Yahoo Finance for {ticker}: {e}")
            return None

    async def fetch_vix_complex(self) -> dict:
        """
        Fetch VIX complex data (VIX, VVIX, VIX9D, VIX3M).

        Returns:
            Dictionary with VIX complex values
        """
        vix_tickers = {
            "vix": "^VIX",
            "vvix": "^VVIX",
            "vix9d": "^VIX9D",
            "vix3m": "^VIX3M",
            "vix6m": "^VIX6M",
        }

        results = {}

        for key, ticker in vix_tickers.items():
            try:
                stock = yf.Ticker(ticker)
                df = stock.history(period="1d", interval="1m")

                if not df.empty:
                    results[key] = float(df.iloc[-1]["Close"])
                else:
                    results[key] = None

            except Exception as e:
                print(f"Error fetching {ticker}: {e}")
                results[key] = None

        # Also fetch SPY for VRP calculation
        try:
            spy = yf.Ticker("SPY")
            spy_df = spy.history(period="1d", interval="1m")
            if not spy_df.empty:
                results["spy_close"] = float(spy_df.iloc[-1]["Close"])

            # Get 20-day history for realized vol calculation
            spy_hist = spy.history(period="1mo", interval="1d")
            if len(spy_hist) >= 20:
                returns = spy_hist["Close"].pct_change().dropna()
                realized_vol = returns.std() * (252**0.5) * 100  # Annualized in %
                results["spy_realized_vol"] = float(realized_vol)
        except Exception as e:
            print(f"Error fetching SPY data: {e}")
            results["spy_close"] = None
            results["spy_realized_vol"] = None

        return results
