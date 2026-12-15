# StockVector

# StockVector


---

## Tips for making it read as personal practice

If you want it to feel more clearly like a personal project, you can also:

- **Add a "Purpose" line** instead of the blockquote: `Personal practice project — built to learn PCA on financial data.`
- **Add an "About this project" section** after the intro:
  ```markdown
  ## About this project
  This is a personal practice project. I wrote it to explore PCA on stock returns and to practice structuring a Python CLI project. Feedback and suggestions are welcome, but it is not maintained as a production tool.

StockVector is a Python command-line tool for exploring how stock returns move together...

StockVector is a Python command-line tool for exploring how stock returns move together. It applies principal component analysis (PCA) to standardized daily returns for **10 stocks across six GICS sectors**. Each successful analysis produces a variance breakdown, stock weights, daily component scores, and a four-panel chart.

## Research objectives

- **Within sectors**, measure how much variation a few common components explain and which stocks carry the largest weights.
- **Across sectors**, fit a separate model to all ten stocks to examine patterns that span sector boundaries.
- **For each model**, find the fewest components that explain at least 80% of total variance.

Each fit defines its own axes. PC1 for Financials and PC1 for the combined universe describe different combinations of stocks.

## Stock universe

The `SECTORS` mapping in the [package configuration](src/__init__.py) groups stocks by Global Industry Classification Standard (GICS) sector. Each ticker belongs to one group. The table gives the exact sector names accepted by the CLI.

| GICS sector | Stocks |
| --- | --- |
| Information Technology | Apple (`AAPL`), Microsoft (`MSFT`), NVIDIA (`NVDA`) |
| Communication Services | Alphabet Class A (`GOOGL`) |
| Financials | JPMorgan Chase (`JPM`), Bank of America (`BAC`) |
| Energy | Exxon Mobil (`XOM`), Chevron (`CVX`) |
| Health Care | Johnson & Johnson (`JNJ`) |
| Consumer Staples | Procter & Gamble (`PG`) |

In each single-stock sector, PC1 explains 100% of variance by construction. Measuring co-movement requires at least two stocks.

## Installation and setup

Install Git and uv. The project requires Python 3.12 or later and selects Python 3.12 in `.python-version`. If needed, install that interpreter with `uv python install 3.12`.

Copy the HTTPS clone URL from the repository's **Code** menu on GitHub. Replace `REPOSITORY_URL` below with that URL.

```sh
git clone REPOSITORY_URL stock-vector
cd stock-vector
uv sync
uv run python main.py --help
```

`uv sync` prepares the project environment in `.venv/`. Run the commands below from the repository root. StockVector requires no API key or `.env` configuration.

## Input data

The repository excludes `data/`. A fresh clone needs either a download or a local CSV. The [Financials example](#use-a-local-csv) works without a market data connection.

### Download adjusted prices

```sh
uv run python main.py --download --all --no-show
```

StockVector requests two years of daily prices from Yahoo Finance through yfinance. It takes `Close` with `auto_adjust=True`, removes dates on which all closing prices are missing, and validates the data before saving `data/raw/stock_prices.csv`.

**Downloads require all ten stocks**, even with `--sector`. If validation fails, the command stops before analysis and preserves the previous CSV.

### Use a local CSV

Create `data/raw/stock_prices.csv` with one row per trading date and one adjusted closing price per stock. For the combined analysis or a complete `--all` run, use these columns.

```csv
Date,AAPL,MSFT,NVDA,GOOGL,JPM,BAC,XOM,CVX,JNJ,PG
```

- Use `YYYY-MM-DD` dates in strictly increasing order. Dates and column names must be unique.
- Include every ticker in the selected group. Prices must be numeric, finite, positive, and complete. Missing values cause validation errors.
- Supply at least three price dates to produce two daily returns. Each selected stock must have nonzero return volatility.

To try **Financials** in a fresh clone, save these illustrative prices as `data/raw/stock_prices.csv`. A local sector run needs only the selected stocks and `Date`.

```csv
Date,JPM,BAC
2025-01-13,100.00,40.00
2025-01-14,101.00,40.80
2025-01-15,100.50,40.60
2025-01-16,102.00,40.90
```

```sh
uv run python main.py --sector "Financials" --no-show
```

Inspect `summary.txt` and `pca.png` in `data/results/sectors/financials/`.

## Running analyses

These commands read the local CSV. The three modes are mutually exclusive.

| Mode | Command |
| --- | --- |
| One sector | `uv run python main.py --sector "Information Technology"` |
| All ten stocks in one model | `uv run python main.py --combined` |
| Six independent sector models, then the combined model | `uv run python main.py --all` |

`uv run python main.py` defaults to the combined analysis. Use any [listed sector](#stock-universe) with `--sector`. By default, the CLI saves and displays the figures. Add `--no-show` to save them without opening plot windows.

With a readable local CSV, `--all` continues after a group's validation error and reports incomplete analyses with exit status `1`. For example, missing `CVX` prices block Energy and the combined model. The other five sectors can still complete.

## Methodology

1. **Select and validate prices.** Each sector uses only its own ticker columns. The combined model starts from all ten price series.
2. **Calculate daily percentage returns.** For adjusted close $P_{t,i}$ of stock $i$, the return is $r_{t,i} = 100(P_{t,i}/P_{t-1,i} - 1)$. The first row has no previous price, so $N$ price rows yield $N-1$ returns per stock.
3. **Standardize each stock.** Compute $z_{t,i} = (r_{t,i} - \mu_i)/\sigma_i$ using the mean and population standard deviation (`ddof=0`) of that stock's returns over the sample.
4. **Fit PCA.** A fresh scikit-learn `PCA()` model fits the standardized matrix with dates as rows and stocks as columns. The model retains all available components, ordered by decreasing explained variance.
5. **Measure variance concentration.** The explained variance ratio is each component's share of total variance. StockVector sums these ratios in order and reports the first component count reaching 80%.

**Loadings** are the signed weights in `components_.T`, with one row per stock. A larger absolute weight gives that stock more influence on the component. **Scores** are each trading date's coordinates on the fitted axes.

## Outputs

Sector directories use lowercase names with underscores, such as `information_technology`.

| Analysis | Return datasets | PCA reports |
| --- | --- | --- |
| One sector | `data/processed/sectors/<sector>/` | `data/results/sectors/<sector>/` |
| Combined | `data/processed/` | `data/results/combined/` |

| File | Contents |
| --- | --- |
| `daily_returns.csv` | Daily percentage changes by ticker. A value of `2.5` means a 2.5% gain. |
| `stock_returns.csv` | Standardized daily returns used to fit PCA. |
| `variance.csv` | Explained and cumulative variance ratios as fractions by component. |
| `loadings.csv` | Stock weights for every fitted component. |
| `scores.csv` | Scores for every date and component. |
| `summary.txt` | Stocks, observation count, date range, variance percentages, 80% component count, and loadings. |
| `pca.png` | Explained variance bars, cumulative variance with the 80% threshold, a loadings heatmap, and daily scores for up to the first two components. |

Reruns reuse the same paths. **Check `summary.txt` first.** A processing or PCA validation error replaces the summary, while charts and tables from an earlier run can remain.

## Project structure

```text
stock-vector/
├── main.py              CLI and analysis orchestration
├── src/
│   ├── __init__.py      Sector membership, ticker order, and data paths
│   ├── loader.py        StockDataLoader handles prices, validation, and CSV I/O
│   ├── processor.py     StockDataProcessor computes and standardizes returns
│   ├── engine.py        PCAEngine fits models and reports results
│   └── visualizer.py    PCAVisualizer builds four-panel figures
├── data/                Local inputs and generated outputs, ignored by Git
│   ├── raw/             Adjusted closing prices
│   ├── processed/       Percentage and standardized returns
│   └── results/         Sector and combined PCA reports
├── .python-version      Python version selected by uv
├── pyproject.toml       Project metadata, dependencies, and build configuration
├── uv.lock              Resolved dependency versions
├── .gitignore           Local environment and generated file exclusions
└── README.md            Setup, usage, and methodology
```

## Technologies

| Role | Tools |
| --- | --- |
| Runtime, environment, and build | Python, uv, Hatchling |
| Market data | yfinance, with `curl-cffi` declared as a dependency |
| Data preparation and numerical operations | pandas, NumPy |
| Principal component analysis | scikit-learn |
| Charts and heatmaps | Matplotlib, seaborn |

## Limitations and future improvements

### Current limitations

- Sector coverage is uneven. Sectors with more stocks contribute more columns to the combined model.
- Returns use consecutive rows in the input. A gap in trading dates can produce a multi-session return because the loader checks date order and uniqueness without consulting a trading calendar.
- The CLI selects a separate output path for each sector. When calling `StockDataProcessor` directly with a subset of tickers, pass `output_path` explicitly to avoid overwriting the combined returns file.
- Yahoo Finance can rate-limit downloads. Use a valid saved CSV when a refresh is unavailable.

### Possible improvements

Future work could expand single-stock sectors, check dates against a trading calendar, and keep separate reports for each run.
