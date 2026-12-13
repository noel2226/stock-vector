from collections.abc import Sequence
from pathlib import Path
from typing import TypedDict

import numpy as np
import pandas as pd
from sklearn.decomposition import PCA

from . import RETURNS_PATH, TICKERS
from .loader import StockDataLoader


class PCAResults(TypedDict):
    """Fitted PCA and labeled outputs for reporting and visualization."""

    model: PCA
    explained_variance: pd.Series
    cumulative_variance: pd.Series
    components_80: int | None
    loadings: pd.DataFrame
    scores: pd.DataFrame


class PCAEngine:
    """Fit PCA to standardized stock returns and summarize the components."""

    def __init__(self, tickers: Sequence[str] = TICKERS) -> None:
        self.tickers = tuple(tickers)
        self.results: PCAResults | None = None

    @staticmethod
    def validate_returns(
        returns: pd.DataFrame, tickers: Sequence[str] = TICKERS
    ) -> pd.DataFrame:
        """Check PCA inputs and put the stock features in the required order."""
        returns = StockDataLoader.prepare_stock_table(returns, tickers)
        if returns.empty:
            raise ValueError("No return observations available.")
        if returns.isna().any().any():
            raise ValueError("Missing values detected in returns.")
        if not np.isfinite(returns.to_numpy()).all():
            raise ValueError("Non-finite values detected in returns.")
        if len(returns) < 2:
            raise ValueError("PCA requires at least two return observations.")
        constant = returns.columns[returns.nunique() < 2].tolist()
        if constant:
            raise ValueError(f"PCA requires varying returns for each stock: {constant}")
        return returns

    def fit(self, returns: pd.DataFrame) -> PCAResults:
        """Fit all components and retain the first count reaching 80% variance."""
        returns = self.validate_returns(returns, self.tickers)
        pca = PCA()
        scores = pca.fit_transform(returns)
        components = [f"PC{i + 1}" for i in range(pca.n_components_)]

        explained_variance = pd.Series(
            pca.explained_variance_ratio_,
            index=components,
            name="Explained Variance",
        )
        cumulative_variance = explained_variance.cumsum()
        components_80 = (
            int(cumulative_variance.searchsorted(0.80)) + 1
            if cumulative_variance.iloc[-1] >= 0.80
            else None
        )

        results: PCAResults = {
            "model": pca,
            "explained_variance": explained_variance,
            "cumulative_variance": cumulative_variance,
            "components_80": components_80,
            "loadings": pd.DataFrame(
                pca.components_.T, index=returns.columns, columns=components
            ),
            "scores": pd.DataFrame(scores, index=returns.index, columns=components),
        }
        self.results = results
        return results

    def print_summary(
        self, name: str = "Stock PCA", *, output_dir: Path | None = None
    ) -> None:
        """Report PCA results and optionally save the summary and full tables."""
        if self.results is None:
            raise RuntimeError("Fit PCA before requesting a summary.")

        results = self.results
        scores = results["scores"]
        loadings = results["loadings"]
        variance = pd.DataFrame({
            "Explained variance": results["explained_variance"],
            "Cumulative variance": results["cumulative_variance"],
        })
        lines = [
            name,
            f"Stocks ({len(self.tickers)}): {', '.join(self.tickers)}",
            f"Daily returns: {len(scores)} ({scores.index[0]:%Y-%m-%d} to {scores.index[-1]:%Y-%m-%d})",
        ]
        if len(self.tickers) == 1:
            lines.append("Single stock: PC1 explains 100% by construction. No cross-stock comparison.")
        lines.extend([
            "",
            variance.to_string(float_format="{:.2%}".format),
            f"Components required for 80% variance: {results['components_80']}",
            "",
            "Component loadings:",
            loadings.to_string(float_format="{:.4f}".format),
        ])
        summary = "\n".join(lines)
        print(summary)
        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            variance.to_csv(output_dir / "variance.csv", index_label="Component")
            loadings.to_csv(output_dir / "loadings.csv", index_label="Ticker")
            StockDataLoader.write_stock_csv(scores, output_dir / "scores.csv")
            (output_dir / "summary.txt").write_text(summary + "\n", encoding="utf-8")

    def run_from_csv(self, path: Path = RETURNS_PATH) -> PCAResults:
        """Fit PCA to saved standardized returns and report the results."""
        results = self.fit(StockDataLoader.read_stock_csv(path))
        self.print_summary()
        return results
