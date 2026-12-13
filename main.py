"""Run StockVector PCA for one sector, all stocks, or both in sequence."""

import argparse
from pathlib import Path

import matplotlib.pyplot as plt
import pandas as pd

from src import RESULTS_DIR, RETURNS_PATH, SECTORS, TICKERS
from src.engine import PCAEngine, PCAResults
from src.loader import StockDataLoader
from src.processor import StockDataProcessor
from src.visualizer import PCAVisualizer


def run_analysis(
    prices: pd.DataFrame, sector: str | None = None, *, show: bool = True
) -> PCAResults:
    """Fit a fresh model on one sector or the entire stock universe."""
    name = sector or "Combined"
    if sector is None:
        tickers = TICKERS
        returns_path = RETURNS_PATH
        output_dir = RESULTS_DIR / "combined"
    else:
        tickers = SECTORS[sector]
        folder = Path("sectors") / sector.lower().replace(" ", "_")
        returns_path = RETURNS_PATH.parent / folder / RETURNS_PATH.name
        output_dir = RESULTS_DIR / folder

    print(f"\n--- {name} ---")
    processor = StockDataProcessor(returns_path, tickers=tickers)
    engine = PCAEngine(tickers)
    try:
        returns = processor.process(
            prices, daily_path=returns_path.with_name("daily_returns.csv")
        )
        results = engine.fit(returns)
    except ValueError as exc:
        output_dir.mkdir(parents=True, exist_ok=True)
        (output_dir / "summary.txt").write_text(
            f"{name}\nAnalysis failed for {', '.join(tickers)}.\n{exc}\n"
            "This run produced no PCA results. Any existing charts or tables are from an earlier run.\n",
            encoding="utf-8",
        )
        raise

    engine.print_summary(name, output_dir=output_dir)
    figure = PCAVisualizer(results).plot_all(name)
    figure.savefig(output_dir / "pca.png", dpi=150)
    if not show:
        plt.close(figure)
    print(f"Saved results to: {output_dir}")
    return results


def main(
    *,
    download: bool = False,
    sector: str | None = None,
    all_sectors: bool = False,
    show: bool = True,
) -> None:
    """Run the requested analyses, reporting incomplete groups independently."""
    loader = StockDataLoader()
    # Validate only the selected stocks inside each analysis.
    prices = loader.download() if download else loader.read_stock_csv(loader.path)
    groups = [*SECTORS, None] if all_sectors else [sector]
    failures = []
    for group in groups:
        try:
            run_analysis(prices, group, show=show)
        except ValueError as exc:
            failures.append(f"{group or 'Combined'}: {exc}")

    if show and plt.get_fignums():
        plt.show()
    if failures:
        raise ValueError("Incomplete analyses:\n" + "\n".join(failures))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sector", choices=SECTORS, help="Analyze one GICS sector.")
    mode.add_argument(
        "--combined", action="store_true", help="Analyze all stocks together (default)."
    )
    mode.add_argument(
        "--all", action="store_true", help="Run each sector first, then the combined PCA."
    )
    parser.add_argument(
        "--download",
        action="store_true",
        help="Download and save two years of prices before running the analysis.",
    )
    parser.add_argument("--no-show", action="store_true", help="Save plots without opening windows.")
    args = parser.parse_args()
    try:
        main(
            download=args.download,
            sector=args.sector,
            all_sectors=args.all,
            show=not args.no_show,
        )
    except (OSError, ValueError) as exc:
        parser.exit(1, f"{exc}\n")
