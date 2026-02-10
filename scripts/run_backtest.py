#!/usr/bin/env python3
"""
Run a backtest using BacktestNode with configuration-driven setup.

This is the main entry point for executing backtests. It orchestrates the
full workflow:
  1. Generate or load market data
  2. Prepare a ParquetDataCatalog
  3. Build BacktestRunConfig objects
  4. Execute via BacktestNode
  5. Display results

Usage:
    python scripts/run_backtest.py
    python scripts/run_backtest.py --instrument ETHUSDT-PERP.BINANCE --fast-ema 10 --slow-ema 20
    python scripts/run_backtest.py --catalog-path /path/to/existing/catalog --skip-data-prep
    python scripts/run_backtest.py --help
"""

import argparse
import logging
import sys
from pathlib import Path

# Ensure the project root is on the Python path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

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
        help="Instrument ID to trade (default: ETHUSDT-PERP.BINANCE)",
    )
    parser.add_argument(
        "--venue",
        type=str,
        default="BINANCE",
        help="Venue name (default: BINANCE)",
    )
    parser.add_argument(
        "--catalog-path",
        type=str,
        default=None,
        help="Path to data catalog (default: ./data_catalog)",
    )
    parser.add_argument(
        "--skip-data-prep",
        action="store_true",
        help="Skip data preparation (use existing catalog)",
    )
    parser.add_argument(
        "--trade-size",
        type=str,
        default="0.1",
        help="Trade size per order (default: 0.1)",
    )
    parser.add_argument(
        "--fast-ema",
        type=int,
        default=10,
        help="Fast EMA period (default: 10)",
    )
    parser.add_argument(
        "--slow-ema",
        type=int,
        default=20,
        help="Slow EMA period (default: 20)",
    )
    parser.add_argument(
        "--start",
        type=str,
        default="2024-01-01",
        help="Data start date (default: 2024-01-01)",
    )
    parser.add_argument(
        "--end",
        type=str,
        default="2024-01-31",
        help="Data end date (default: 2024-01-31)",
    )
    parser.add_argument(
        "--starting-balance",
        type=str,
        default="1_000_000 USDT",
        help='Starting balance (default: "1_000_000 USDT")',
    )
    parser.add_argument(
        "--log-level",
        type=str,
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="Backtest engine log level (default: INFO)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()

    # Resolve catalog path
    catalog_path = args.catalog_path
    if catalog_path is None:
        catalog_path = str(Path(__file__).resolve().parent.parent / "data_catalog")

    # Step 1 & 2: Prepare data catalog
    if not args.skip_data_prep:
        logger.info("Step 1: Generating sample trade data...")
        trade_data = generate_sample_trade_data(
            symbol=args.instrument.split(".")[0],
            start=args.start,
            end=args.end,
        )

        logger.info("Step 2: Preparing data catalog at %s", catalog_path)
        prepare_catalog(
            catalog_path=catalog_path,
            instrument_id=args.instrument,
            trade_data=trade_data,
        )
    else:
        logger.info("Skipping data preparation (using existing catalog)")

    # Steps 3-5: Build configuration and run backtest
    logger.info("Step 3-4: Building backtest configurations...")
    configs = build_backtest_configs(
        catalog_path=catalog_path,
        instrument_id=args.instrument,
        venue_name=args.venue,
        starting_balances=[args.starting_balance],
        trade_size=args.trade_size,
        fast_ema_period=args.fast_ema,
        slow_ema_period=args.slow_ema,
        log_level=args.log_level,
    )

    logger.info("Step 5: Running backtest via BacktestNode...")
    results, node = run_backtest(configs)

    # Step 6: Display results
    logger.info("Step 6: Extracting and displaying results...")
    display_results(results, node)

    # Cleanup
    node.dispose()
    logger.info("Backtest complete. Node disposed.")


if __name__ == "__main__":
    main()
