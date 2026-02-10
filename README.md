# Backtest with BacktestNode (NautilusTrader)

> Configuration-driven backtesting of trading strategies using NautilusTrader's BacktestNode with data sourced from a ParquetDataCatalog.

## Overview

### What is this?

A complete workflow for running historical backtests of algorithmic trading strategies using [NautilusTrader](https://github.com/nautechsystems/nautilus_trader)'s `BacktestNode`. Instead of writing procedural setup code, you define your backtest as a set of configuration objects (venue, data source, strategy, engine settings) and let the `BacktestNode` handle orchestration, data loading, and lifecycle management.

### Why use this?

Manual backtest setup with `BacktestEngine` requires writing boilerplate code for each scenario: creating the engine, adding venues, loading instruments, wrangling data, and running the test. `BacktestNode` replaces all of this with declarative configuration objects that are:

- **Serializable** -- configurations can be saved to JSON for experiment tracking and reproducibility
- **Batch-friendly** -- run multiple parameter combinations in a single execution
- **Catalog-integrated** -- data is loaded automatically from a `ParquetDataCatalog`

Without this workflow, you would need to manually wire up each backtest run, handle data loading yourself, and write custom code for comparing results across parameter sets.

### When to use this?

Use this workflow when you:

- Already have market data stored in a `ParquetDataCatalog` (or can generate it)
- Want to run multiple backtest scenarios systematically
- Need reproducible, config-driven experiment execution
- Are integrating backtests into CI/CD pipelines or automated testing

**Example use cases:**
- Parameter optimization: sweep across EMA periods, position sizes, or other strategy parameters
- Strategy validation: compare multiple strategies on the same market data
- Venue configuration testing: test different fee models, latency models, or account types
- Regression testing: run backtests automatically to detect strategy behavior changes

---

## Quick Start

### Prerequisites

- Python 3.10+
- NautilusTrader >= 1.200.0

### Installation

```bash
git clone https://github.com/leeroopedia/workflow-nautechsystems-nautilus-trader-backtest-with-backtestnode.git
cd workflow-nautechsystems-nautilus-trader-backtest-with-backtestnode
pip install -r requirements.txt
```

### Basic Usage

```bash
# Run a single backtest with default settings (generates sample data automatically)
python scripts/run_backtest.py

# Customize instrument and EMA periods
python scripts/run_backtest.py --instrument ETHUSDT-PERP.BINANCE --fast-ema 10 --slow-ema 30

# Run a parameter sweep across EMA combinations
python scripts/run_parameter_sweep.py
```

---

## Project Structure

```
workflow-nautechsystems-nautilus-trader-backtest-with-backtestnode/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── default.yaml              # Reference configuration parameters
├── src/
│   ├── __init__.py
│   ├── strategies/
│   │   ├── __init__.py
│   │   └── ema_cross.py          # EMA crossover strategy implementation
│   ├── data/
│   │   ├── __init__.py
│   │   ├── sample_data.py        # Synthetic data generation for demos
│   │   └── catalog_setup.py      # ParquetDataCatalog preparation
│   ├── backtest/
│   │   ├── __init__.py
│   │   ├── config_builder.py     # BacktestRunConfig construction
│   │   └── runner.py             # BacktestNode execution wrapper
│   └── analysis/
│       ├── __init__.py
│       └── results.py            # Result extraction and comparison
└── scripts/
    ├── run_backtest.py           # Main entry point: single backtest
    └── run_parameter_sweep.py    # Multi-run parameter optimization
```

**Why this structure?** The code is organized by responsibility in the backtest workflow: data preparation, strategy definition, backtest configuration, and result analysis. Each module maps to a distinct step in the `BacktestNode` workflow, making it straightforward to extend any single concern (e.g., add a new strategy, change the data source) without touching others.

---

## Configuration

Configuration is built programmatically through `src/backtest/config_builder.py`. The `config/default.yaml` file serves as a reference for available parameters.

### Key Parameters

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--instrument` | Trading instrument ID | `ETHUSDT-PERP.BINANCE` |
| `--venue` | Simulated exchange venue | `BINANCE` |
| `--trade-size` | Order quantity per trade | `0.1` |
| `--fast-ema` | Fast EMA lookback period | `10` |
| `--slow-ema` | Slow EMA lookback period | `20` |
| `--starting-balance` | Account starting balance | `1_000_000 USDT` |
| `--catalog-path` | Path to ParquetDataCatalog | `./data_catalog` |
| `--log-level` | Engine logging verbosity | `INFO` |

### BacktestNode Configuration Hierarchy

```
BacktestRunConfig
├── venues: [BacktestVenueConfig]      # Exchange simulation settings
│   ├── name, oms_type, account_type
│   ├── starting_balances
│   └── fill_model, latency_model, fee_model (optional)
├── data: [BacktestDataConfig]         # Data source configuration
│   ├── catalog_path, data_cls
│   ├── instrument_id
│   └── start_time, end_time (optional filters)
└── engine: BacktestEngineConfig       # Engine-level settings
    ├── strategies: [ImportableStrategyConfig]
    │   ├── strategy_path (module:ClassName)
    │   ├── config_path (module:ConfigClassName)
    │   └── config (dict of strategy parameters)
    └── logging, run_analysis, trader_id
```

---

## Detailed Usage

### Step-by-Step Guide

The workflow follows 6 steps, matching the `BacktestNode` execution model:

**Step 1: Prepare the Data Catalog**

Data must be stored in a `ParquetDataCatalog` before running backtests. The demo scripts generate synthetic data automatically, but for real usage you would load market data from providers like Databento or Tardis.

```python
from src.data.catalog_setup import prepare_catalog
from src.data.sample_data import generate_sample_trade_data

trade_data = generate_sample_trade_data(start="2024-01-01", end="2024-01-31")
catalog = prepare_catalog(
    catalog_path="/absolute/path/to/catalog",
    instrument_id="ETHUSDT-PERP.BINANCE",
    trade_data=trade_data,
)
```

**Step 2-4: Build Configuration Objects**

```python
from src.backtest.config_builder import build_backtest_configs

configs = build_backtest_configs(
    catalog_path="/absolute/path/to/catalog",
    instrument_id="ETHUSDT-PERP.BINANCE",
    fast_ema_period=10,
    slow_ema_period=20,
    trade_size="0.1",
)
```

**Step 5: Run the Backtest**

```python
from src.backtest.runner import run_backtest

results, node = run_backtest(configs)
```

**Step 6: Analyze Results**

```python
from src.analysis.results import display_results, compare_results

display_results(results, node)

# For multi-run comparison
comparison_df = compare_results(results)
print(comparison_df)

node.dispose()
```

### Using Your Own Strategy

Replace the EMA crossover strategy by:

1. Create a new strategy file in `src/strategies/`
2. Implement a `StrategyConfig` subclass and a `Strategy` subclass
3. Update `build_strategy_config()` in `config_builder.py` with the new paths

```python
# In config_builder.py
strategy = build_strategy_config(
    strategy_path="src.strategies.my_strategy:MyStrategy",
    config_path="src.strategies.my_strategy:MyStrategyConfig",
    config={"param1": "value1", "param2": 42},
)
```

### Using Real Market Data

Replace sample data generation with real data loading:

```python
import pandas as pd

# Load from CSV
trade_data = pd.read_csv("my_data.csv", index_col=0, parse_dates=True)
trade_data.index = trade_data.index.tz_localize("UTC")

# Or use NautilusTrader's Databento loader
from nautilus_trader.adapters.databento.loaders import DatabentoDataLoader
loader = DatabentoDataLoader()
data = loader.from_dbn_file("path/to/data.dbn")
```

---

## Development

### Running Syntax Checks

```bash
python -m py_compile src/strategies/ema_cross.py
python -m py_compile src/backtest/config_builder.py
python -m py_compile scripts/run_backtest.py
```

---

## References

- [NautilusTrader GitHub Repository](https://github.com/nautechsystems/nautilus_trader)
- [NautilusTrader Documentation](https://nautilustrader.io/docs)
- [BacktestNode API Reference](https://nautilustrader.io/docs/api_reference/backtest/node)
- [ParquetDataCatalog Guide](https://nautilustrader.io/docs/concepts/data)

---

## License

This project is provided as-is for educational and demonstration purposes. NautilusTrader is licensed under the [GNU Lesser General Public License v3.0](https://www.gnu.org/licenses/lgpl-3.0.en.html).
