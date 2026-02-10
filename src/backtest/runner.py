"""
Backtest execution via BacktestNode.

Wraps the BacktestNode lifecycle: construction, execution, result extraction,
and resource cleanup.
"""

import logging

from nautilus_trader.backtest.config import BacktestRunConfig
from nautilus_trader.backtest.node import BacktestNode
from nautilus_trader.backtest.results import BacktestResult

logger = logging.getLogger(__name__)


def run_backtest(
    configs: list[BacktestRunConfig],
) -> tuple[list[BacktestResult], BacktestNode]:
    """
    Execute one or more backtest runs using BacktestNode.

    Creates a BacktestNode with the provided configurations, runs all
    backtests, and returns results along with the node (for further
    inspection of engines if needed).

    Parameters
    ----------
    configs : list[BacktestRunConfig]
        One or more backtest run configurations.

    Returns
    -------
    tuple[list[BacktestResult], BacktestNode]
        A tuple of (results, node). The node is returned so callers can
        access engines via node.get_engines() for detailed reports.

    """
    logger.info("Creating BacktestNode with %d run config(s)", len(configs))
    node = BacktestNode(configs=configs)

    logger.info("Starting backtest execution...")
    results = node.run()
    logger.info("Backtest execution complete: %d result(s)", len(results))

    return results, node
