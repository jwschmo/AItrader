"""
Base class for data fetchers.
"""
from abc import ABC, abstractmethod
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel


class OHLCVData(BaseModel):
    """OHLCV data point."""

    ticker: str
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    adjusted_close: Optional[float] = None


class FetcherBase(ABC):
    """
    Abstract base class for data fetchers.
    """

    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key
        self.source_name = self.__class__.__name__.replace("Fetcher", "").lower()

    @abstractmethod
    async def fetch_daily_prices(
        self, ticker: str, start_date: datetime, end_date: datetime
    ) -> List[OHLCVData]:
        """
        Fetch daily OHLCV data for a ticker.

        Args:
            ticker: Stock/ETF ticker symbol
            start_date: Start date
            end_date: End date

        Returns:
            List of OHLCV data points
        """
        pass

    @abstractmethod
    async def fetch_latest_price(self, ticker: str) -> Optional[OHLCVData]:
        """
        Fetch latest price for a ticker.

        Args:
            ticker: Stock/ETF ticker symbol

        Returns:
            Latest OHLCV data or None
        """
        pass

    def _validate_ticker(self, ticker: str) -> str:
        """Validate and normalize ticker symbol."""
        return ticker.upper().strip()

    def _validate_dates(self, start_date: datetime, end_date: datetime) -> None:
        """Validate date range."""
        if start_date >= end_date:
            raise ValueError("start_date must be before end_date")
        if end_date > datetime.now():
            raise ValueError("end_date cannot be in the future")
