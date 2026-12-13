import csv
from collections.abc import Sequence
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import yfinance as yf

from . import PRICE_PATH, TICKERS


class StockDataLoader:
    """Manage adjusted closing prices and the project's dated stock CSVs."""

    def __init__(self, path: Path = PRICE_PATH) -> None:
        self.path = path

    @staticmethod
    def read_stock_csv(path: Path) -> pd.DataFrame:
        """Read a dated table and catch duplicate headers before pandas renames them."""
        with path.open(encoding="utf-8-sig", newline="") as source:
            header = next(csv.reader(source), [])
            if len(header) != len(set(header)):
                raise ValueError(f"Duplicate column names in {path.name}.")
            source.seek(0)
            return pd.read_csv(source, index_col="Date")

    @staticmethod
    def write_stock_csv(data: pd.DataFrame, path: Path) -> None:
        """Replace the previous CSV only after the entire new table is written."""
        path.parent.mkdir(parents=True, exist_ok=True)
        temporary = path.with_name(f".{path.name}.{uuid4().hex}.tmp")
        try:
            data.to_csv(temporary, index_label="Date")
            temporary.replace(path)
        finally:
            temporary.unlink(missing_ok=True)

    @staticmethod
    def prepare_stock_table(
        data: pd.DataFrame, tickers: Sequence[str] = TICKERS
    ) -> pd.DataFrame:
        """Check dates and select the required tickers for either prices or returns."""
        if not tickers or len(set(tickers)) != len(tickers):
            raise ValueError("Select at least one stock and list each ticker only once.")
        missing_tickers = set(tickers) - set(data.columns)
        if missing_tickers:
            raise ValueError(f"Missing stock columns: {sorted(missing_tickers)}")
        if data.columns.has_duplicates:
            raise ValueError("Duplicate stock columns found.")

        data = data.loc[:, list(tickers)].copy()
        data.index = pd.to_datetime(data.index)
        if data.index.hasnans:
            raise ValueError("Missing dates found in stock data.")
        if data.index.has_duplicates:
            raise ValueError("Duplicate dates found in stock data.")
        if not data.index.is_monotonic_increasing:
            raise ValueError("Stock data must be ordered by date.")
        return data.apply(pd.to_numeric, errors="raise")

    @classmethod
    def validate_prices(
        cls, prices: pd.DataFrame, tickers: Sequence[str] = TICKERS
    ) -> pd.DataFrame:
        """Check the price history and return the required columns in ticker order."""
        prices = cls.prepare_stock_table(prices, tickers)
        if prices.empty:
            raise ValueError("No stock prices available.")

        missing = prices.isna().sum()
        if missing.any():
            counts = missing[missing > 0].to_dict()
            raise ValueError(f"Missing stock prices detected. Counts by ticker: {counts}")
        if not np.isfinite(prices.to_numpy()).all():
            raise ValueError("Non-finite stock prices detected.")
        if (prices <= 0).any().any():
            raise ValueError("Stock prices must be positive.")
        return prices

    def load(self, tickers: Sequence[str] = TICKERS) -> pd.DataFrame:
        """Read the saved prices and validate the selected stocks only."""
        return self.validate_prices(self.read_stock_csv(self.path), tickers)

    def save(self, prices: pd.DataFrame) -> pd.DataFrame:
        """Validate prices before replacing the raw CSV and return the saved data."""
        prices = self.validate_prices(prices)
        self.write_stock_csv(prices, self.path)
        print(f"Saved prices to: {self.path}")
        return prices

    def download(self) -> pd.DataFrame:
        """Download and save two years of daily adjusted closing prices."""
        data = yf.download(
            tickers=TICKERS,
            period="2y",
            interval="1d",
            auto_adjust=True,
            group_by="column",
            progress=False,
        )
        if data is None or data.empty:
            raise ValueError("No stock data was downloaded.")
        if "Close" not in data or not isinstance(data["Close"], pd.DataFrame):
            raise ValueError("No closing prices by ticker were downloaded.")

        # Only discard dates with no observations for any stock.
        prices = data["Close"].dropna(how="all")
        saved = self.save(prices)
        print(f"Downloaded {len(saved)} trading dates.")
        return saved
