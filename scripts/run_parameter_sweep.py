#!/usr/bin/env python3
"""
Run a parameter sweep across EMA period combinations using BacktestNode.

Demonstrates the multi-scenario capability of BacktestNode by running
multiple backtest configurations with different strategy parameters and
comparing results in a summary table.

Usage:
    python scripts/run_parameter_sweep.py
    python scripts/run_parameter_sweep.py --fast-ema-range 5 15 --slow-ema-range 20 40 --step 5
    python scripts/run_parameter_sweep.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from nautilus_trader.backtest.config import BacktestRunConfig

from src.analysis.results import compare_results
from src.analysis.results import display_results
from src.backtest.config_builder import build_backtest_configs
from src.backtest.runner import run_backtest
from src.data.catalog_setup import prepare_catalog
from src.data.sample_data import generate_sample_trade_data

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    parser.add_argument(
        "--instrument",
        type=str,
        default="ETHUSDT-PERP.BINANCE",
        help="Instrument ID (default: ETHUSDT-PERP.BINANCE)",
    )
    parser.add_argument(
        "--fast-ema-range",
        type=int,
        nargs=2,
        default=[5, 15],
        metavar=("MIN", "MAX"),
        help="Fast EMA period range (default: 5 15)",
    )
    parser.add_argument(
        "--slow-ema-range",
        type=int,
        nargs=2,
        default=[20, 40],
        metavar=("MIN", "MAX"),
        help="Slow EMA period range (default: 20 40)",
    )
    parser.add_argument(
        "--step",
        type=int,
        default=5,
        help="Step size for EMA period ranges (default: 5)",
    )
    parser.add_argument(
        "--trade-size",
        type=str,
        default="0.1",
        help="Trade size per order (default: 0.1)",
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="WARNING",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Backtest engine log level (default: WARNING for sweep)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Resolve catalog path
    catalog_path = str(Path(__file__).resolve().parent.parent / "data_catalog")

    # Prepare data (once for all runs)
    logger.info("Preparing sample data...")
    trade_data = generate_sample_trade_data(
        symbol=args.instrument.split(".")[0],
        start="2024-01-01",
        end="2024-01-31",
    )
    prepare_catalog(
        catalog_path=catalog_path,
        instrument_id=args.instrument,
        trade_data=trade_data,
    )

    # Generate parameter combinations
    fast_ema_values = range(
        args.fast_ema_range[0],
        args.fast_ema_range[1] + 1,
        args.step,
    )
    slow_ema_values = range(
        args.slow_ema_range[0],
        args.slow_ema_range[1] + 1,
        args.step,
    )

    # Build configs for each valid combination
    all_configs: list[BacktestRunConfig] = []
    for fast in fast_ema_values:
        for slow in slow_ema_values:
            if fast >= slow:
                continue  # fast must be less than slow

            configs = build_backtest_configs(
                catalog_path=catalog_path,
                instrument_id=args.instrument,
                trade_size=args.trade_size,
                fast_ema_period=fast,
                slow_ema_period=slow,
                log_level=args.log_level,
            )
            all_configs.extend(configs)

    if not all_configs:
        logger.error("No valid parameter combinations found")
        return

    logger.info("Running %d backtest configurations...", len(all_configs))
    results, node = run_backtest(all_configs)

    # Compare results
    comparison = compare_results(results)
    print(f"\n{'='*80}")
    print("  Parameter Sweep Results")
    print(f"{'='*80}")
    print(comparison.to_string(index=False))

    # Cleanup
    node.dispose()
    logger.info("Parameter sweep complete.")


if __name__ == "__main__":
    main()
