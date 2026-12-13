import matplotlib.pyplot as plt
import seaborn as sns
from matplotlib.axes import Axes
from matplotlib.dates import AutoDateLocator, ConciseDateFormatter
from matplotlib.figure import Figure
from matplotlib.ticker import PercentFormatter

from .engine import PCAResults


class PCAVisualizer:
    """Plot variance, stock weights, and daily scores from a fitted PCA."""

    def __init__(self, results: PCAResults) -> None:
        self.results = results

    def plot_explained_variance(self, ax: Axes) -> None:
        """Show each component's share of total variance."""
        variance = self.results["explained_variance"]
        bars = ax.bar(variance.index, variance, color="tab:blue")
        ax.bar_label(bars, fmt="{:.1%}", padding=3, fontsize=9)
        ax.margins(y=0.12)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        ax.set_title("Explained variance by component")

    def plot_cumulative_variance(self, ax: Axes) -> None:
        """Highlight the first component where cumulative variance reaches 80%."""
        cumulative = self.results["cumulative_variance"]
        count = self.results["components_80"]
        ax.plot(cumulative.index, cumulative, marker="o")
        ax.axhline(0.8, color="gray", linestyle="--")
        if count is not None:
            ax.scatter(
                count - 1,
                cumulative.iloc[count - 1],
                color="tab:orange",
                s=80,
                zorder=3,
                label=f"80% reached at PC{count}",
            )
            ax.legend(loc="lower right")
        ax.set_ylim(0, 1.05)
        ax.yaxis.set_major_formatter(PercentFormatter(xmax=1))
        ax.set_title("Cumulative explained variance")

    def plot_loadings(self, ax: Axes) -> None:
        """Show signed component weights for every stock."""
        sns.heatmap(
            self.results["loadings"],
            ax=ax,
            cmap="RdBu_r",
            center=0,
            vmin=-1,
            vmax=1,
            annot=True,
            fmt=".2f",
            annot_kws={"fontsize": 9},
            cbar_kws={"label": "Weight"},
        )
        ax.set_title("Component loadings")

    def plot_scores(self, ax: Axes) -> None:
        """Trace the first two component scores across trading dates."""
        scores = self.results["scores"]
        for component in scores.columns[:2]:
            ax.plot(scores.index, scores[component], label=component, linewidth=1)
        locator = AutoDateLocator(maxticks=8)
        ax.xaxis.set_major_locator(locator)
        ax.xaxis.set_major_formatter(ConciseDateFormatter(locator))
        ax.axhline(0, color="gray", linewidth=0.8, zorder=0)
        ax.set_title("Daily component scores")
        ax.legend()

    def plot_all(self, name: str = "Stock PCA") -> Figure:
        """Build a four-panel figure for the caller to display or save."""
        figure, axes = plt.subplots(2, 2, figsize=(14, 9), layout="constrained")
        stocks = self.results["loadings"].index
        title = f"{name} | {len(stocks)} stocks"
        if len(stocks) == 1:
            title = f"{name} | {stocks[0]} only | PC1 explains 100% by construction"
        figure.suptitle(title, fontsize=15, fontweight="bold")
        self.plot_explained_variance(axes[0, 0])
        self.plot_cumulative_variance(axes[0, 1])
        self.plot_loadings(axes[1, 0])
        self.plot_scores(axes[1, 1])
        return figure
