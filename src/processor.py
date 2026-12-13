from collections.abc import Sequence
from pathlib import Path

import numpy as np
import pandas as pd

from . import PRICE_PATH, RETURNS_PATH, TICKERS
from .loader import StockDataLoader


class StockDataProcessor:
    """Convert validated stock prices into standardized daily returns."""

    def __init__(
        self, output_path: Path = RETURNS_PATH, *, tickers: Sequence[str] = TICKERS
    ) -> None:
        self.output_path = output_path
        self.tickers = tuple(tickers)

    @staticmethod
    def calculate_returns(
        prices: pd.DataFrame, tickers: Sequence[str] = TICKERS
    ) -> pd.DataFrame:
        """Calculate percentage changes between consecutive trading dates."""
        prices = StockDataLoader.validate_prices(prices, tickers)
        if len(prices) < 2:
            raise ValueError("At least two price dates are required for daily returns.")
        return prices.pct_change().iloc[1:] * 100

    @staticmethod
    def standardize(
        returns: pd.DataFrame, tickers: Sequence[str] = TICKERS
    ) -> pd.DataFrame:
        """Center each stock's returns and divide by its population standard deviation."""
        returns = StockDataLoader.prepare_stock_table(returns, tickers)
        if len(returns) < 2:
            raise ValueError("Standardization requires at least two daily returns.")
        if not np.isfinite(returns.to_numpy()).all():
            raise ValueError("Missing or non-finite daily returns detected.")

        means = returns.mean()
        stds = returns.std(ddof=0)
        constant = stds.index[stds == 0].tolist()
        if constant:
            raise ValueError(f"Stocks with zero return volatility: {constant}")

        standardized_returns = (returns - means) / stds
        if standardized_returns.isna().any().any():
            raise ValueError("Missing values found in standardized returns.")
        if not np.isfinite(standardized_returns.to_numpy()).all():
            raise ValueError("Non-finite standardized returns detected.")
        return standardized_returns

    def process(
        self, prices: pd.DataFrame, *, daily_path: Path | None = None
    ) -> pd.DataFrame:
        """Save standardized returns and optionally the unscaled percentage returns."""
        returns = self.calculate_returns(prices, self.tickers)
        standardized_returns = self.standardize(returns, self.tickers)
        if daily_path is not None:
            StockDataLoader.write_stock_csv(returns, daily_path)
        StockDataLoader.write_stock_csv(standardized_returns, self.output_path)
        print(f"Saved standardized returns to: {self.output_path}")
        return standardized_returns

    def process_from_csv(self, path: Path = PRICE_PATH) -> pd.DataFrame:
        """Read the saved raw prices and apply the same processing as in-memory prices."""
        return self.process(StockDataLoader.read_stock_csv(path))
