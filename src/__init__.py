"""Shared inputs and file locations for the stock PCA pipeline."""

from pathlib import Path

# Each stock belongs to exactly one GICS sector. Order determines the PCA columns.
SECTORS: dict[str, tuple[str, ...]] = {
    "Information Technology": ("AAPL", "MSFT", "NVDA"),
    "Communication Services": ("GOOGL",),
    "Financials": ("JPM", "BAC"),
    "Energy": ("XOM", "CVX"),
    "Health Care": ("JNJ",),
    "Consumer Staples": ("PG",),
}

TICKERS = [ticker for tickers in SECTORS.values() for ticker in tickers]
if len(set(TICKERS)) != len(TICKERS):
    raise ValueError("Each stock must be assigned to exactly one sector.")

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
PRICE_PATH = DATA_DIR / "raw" / "stock_prices.csv"
RETURNS_PATH = DATA_DIR / "processed" / "stock_returns.csv"
RESULTS_DIR = DATA_DIR / "results"
