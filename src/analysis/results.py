"""
Backtest result extraction and analysis.

Provides utilities to display individual backtest results and compare
results across multiple runs (e.g., for parameter sweeps).
"""

import logging

import pandas as pd

from nautilus_trader.backtest.engine import BacktestEngine
from nautilus_trader.backtest.node import BacktestNode
from nautilus_trader.backtest.results import BacktestResult

logger = logging.getLogger(__name__)


def display_results(results: list[BacktestResult], node: BacktestNode) -> None:
    """
    Display backtest results to the console.

    Prints summary statistics for each backtest run, including P&L,
    return statistics, order counts, and position counts. Also generates
    detailed reports from each engine's trader.

    Parameters
    ----------
    results : list[BacktestResult]
        Backtest results returned from node.run().
    node : BacktestNode
        The BacktestNode instance (used to access engines for reports).

    """
    for i, result in enumerate(results):
        print(f"\n{'='*60}")
        print(f"  Backtest Run {i + 1}")
        print(f"{'='*60}")
        print(f"  Elapsed time:    {result.elapsed_time:.2f}s")
        print(f"  Total events:    {result.total_events}")
        print(f"  Total orders:    {result.total_orders}")
        print(f"  Total positions: {result.total_positions}")

        if result.stats_pnls:
            print(f"\n  P&L Statistics:")
            for currency, stats in result.stats_pnls.items():
                print(f"    {currency}:")
                for key, value in stats.items():
                    print(f"      {key}: {value}")

        if result.stats_returns:
            print(f"\n  Returns Statistics:")
            for key, value in result.stats_returns.items():
                print(f"    {key}: {value}")

    # Generate detailed reports from engines
    engines = node.get_engines()
    for i, engine in enumerate(engines):
        _print_engine_reports(engine, run_index=i + 1)


def _print_engine_reports(engine: BacktestEngine, run_index: int) -> None:
    """
    Print detailed reports from a BacktestEngine's trader.

    Parameters
    ----------
    engine : BacktestEngine
        The backtest engine to extract reports from.
    run_index : int
        The 1-based index of this run (for display purposes).

    """
    trader = engine.trader

    print(f"\n{'-'*60}")
    print(f"  Detailed Reports - Run {run_index}")
    print(f"{'-'*60}")

    # Account report
    try:
        account_report = trader.generate_account_report()
        if not account_report.empty:
            print(f"\n  Account Report:")
            print(account_report.to_string(index=True))
    except Exception as e:
        logger.debug("Could not generate account report: %s", e)

    # Order fills report
    try:
        fills_report = trader.generate_order_fills_report()
        if not fills_report.empty:
            print(f"\n  Order Fills Report (last 10):")
            print(fills_report.tail(10).to_string(index=True))
    except Exception as e:
        logger.debug("Could not generate order fills report: %s", e)

    # Positions report
    try:
        positions_report = trader.generate_positions_report()
        if not positions_report.empty:
            print(f"\n  Positions Report (last 10):")
            print(positions_report.tail(10).to_string(index=True))
    except Exception as e:
        logger.debug("Could not generate positions report: %s", e)


def compare_results(results: list[BacktestResult]) -> pd.DataFrame:
    """
    Compare results across multiple backtest runs.

    Creates a summary DataFrame with key metrics for each run, useful
    for parameter optimization and strategy comparison.

    Parameters
    ----------
    results : list[BacktestResult]
        A list of backtest results from multiple runs.

    Returns
    -------
    pd.DataFrame
        DataFrame with one row per run and columns for key metrics.

    """
    rows = []
    for i, result in enumerate(results):
        row = {
            "run": i + 1,
            "run_config_id": result.run_config_id,
            "elapsed_time_s": round(result.elapsed_time, 2),
            "total_orders": result.total_orders,
            "total_positions": result.total_positions,
            "total_events": result.total_events,
        }

        # Add P&L for each currency
        if result.stats_pnls:
            for currency, stats in result.stats_pnls.items():
                for stat_name, stat_value in stats.items():
                    row[f"pnl_{currency}_{stat_name}"] = stat_value

        # Add return statistics
        if result.stats_returns:
            for stat_name, stat_value in result.stats_returns.items():
                row[f"returns_{stat_name}"] = stat_value

        rows.append(row)

    df = pd.DataFrame(rows)
    logger.info("Comparison table built with %d runs", len(rows))
    return df
