"""
Backtest configuration and execution via BacktestNode.
"""

from src.backtest.config_builder import build_backtest_configs
from src.backtest.runner import run_backtest

__all__ = ["build_backtest_configs", "run_backtest"]
