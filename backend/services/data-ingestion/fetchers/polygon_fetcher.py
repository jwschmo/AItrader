"""
Polygon.io data fetcher (paid tier).
"""
from datetime import datetime, timedelta
from typing import List, Optional

import httpx

from .base import FetcherBase, OHLCVData


class PolygonFetcher(FetcherBase):
    """
    Fetch market data from Polygon.io.
    """

    def __init__(self, api_key: str):
        super().__init__(api_key)
        self.base_url = "https://api.polygon.io"
        self.source_name = "polygon"

    async def fetch_daily_prices(
        self, ticker: str, start_date: datetime, end_date: datetime
    ) -> List[OHLCVData]:
        """
        Fetch daily OHLCV data from Polygon.io.

        Args:
            ticker: Stock/ETF ticker symbol
            start_date: Start date
            end_date: End date

        Returns:
            List of OHLCV data points
        """
        ticker = self._validate_ticker(ticker)
        self._validate_dates(start_date, end_date)

        # Format dates as YYYY-MM-DD
        start_str = start_date.strftime("%Y-%m-%d")
        end_str = end_date.strftime("%Y-%m-%d")

        url = f"{self.base_url}/v2/aggs/ticker/{ticker}/range/1/day/{start_str}/{end_str}"
        params = {
            "adjusted": "true",
            "sort": "asc",
            "limit": 50000,
            "apiKey": self.api_key,
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()

                data = response.json()

                if data.get("status") != "OK" or not data.get("results"):
                    return []

                # Convert to OHLCVData objects
                results = []
                for bar in data["results"]:
                    # Polygon returns timestamp in milliseconds
                    timestamp = datetime.fromtimestamp(bar["t"] / 1000)

                    results.append(
                        OHLCVData(
                            ticker=ticker,
                            timestamp=timestamp,
                            open=float(bar["o"]),
                            high=float(bar["h"]),
                            low=float(bar["l"]),
                            close=float(bar["c"]),
                            volume=float(bar["v"]),
                            adjusted_close=float(bar["c"]),  # Already adjusted
                        )
                    )

                return results

        except httpx.HTTPStatusError as e:
            print(f"HTTP error fetching data from Polygon for {ticker}: {e}")
            return []
        except Exception as e:
            print(f"Error fetching data from Polygon for {ticker}: {e}")
            return []

    async def fetch_latest_price(self, ticker: str) -> Optional[OHLCVData]:
        """
        Fetch latest price from Polygon.io.

        Args:
            ticker: Stock/ETF ticker symbol

        Returns:
            Latest OHLCV data or None
        """
        ticker = self._validate_ticker(ticker)

        # Get yesterday's date for the latest daily bar
        yesterday = (datetime.now() - timedelta(days=1)).strftime("%Y-%m-%d")

        url = f"{self.base_url}/v2/aggs/ticker/{ticker}/range/1/day/{yesterday}/{yesterday}"
        params = {"adjusted": "true", "apiKey": self.api_key}

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(url, params=params)
                response.raise_for_status()

                data = response.json()

                if data.get("status") != "OK" or not data.get("results"):
                    return None

                bar = data["results"][0]
                timestamp = datetime.fromtimestamp(bar["t"] / 1000)

                return OHLCVData(
                    ticker=ticker,
                    timestamp=timestamp,
                    open=float(bar["o"]),
                    high=float(bar["h"]),
                    low=float(bar["l"]),
                    close=float(bar["c"]),
                    volume=float(bar["v"]),
                    adjusted_close=float(bar["c"]),
                )

        except Exception as e:
            print(f"Error fetching latest price from Polygon for {ticker}: {e}")
            return None

    async def fetch_vix_snapshot(self) -> dict:
        """
        Fetch VIX complex snapshot from Polygon.

        Returns:
            Dictionary with VIX complex values
        """
        # Polygon uses I: prefix for indices
        vix_tickers = ["I:VIX", "I:VVIX", "I:VIX9D", "I:VIX3M"]

        results = {}

        for ticker in vix_tickers:
            url = f"{self.base_url}/v2/snapshot/locale/us/markets/stocks/tickers/{ticker}"
            params = {"apiKey": self.api_key}

            try:
                async with httpx.AsyncClient(timeout=30.0) as client:
                    response = await client.get(url, params=params)
                    response.raise_for_status()

                    data = response.json()

                    if data.get("status") == "OK" and data.get("ticker"):
                        ticker_data = data["ticker"]
                        key = ticker.replace("I:", "").lower()
                        results[key] = ticker_data.get("lastTrade", {}).get("p")

            except Exception as e:
                print(f"Error fetching {ticker} from Polygon: {e}")
                key = ticker.replace("I:", "").lower()
                results[key] = None

        return results
