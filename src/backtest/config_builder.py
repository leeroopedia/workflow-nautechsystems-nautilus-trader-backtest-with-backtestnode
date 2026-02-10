"""
Backtest configuration builder.

Constructs the configuration objects required by BacktestNode:
- BacktestVenueConfig: simulated exchange settings
- BacktestDataConfig: data source and filtering
- ImportableStrategyConfig: strategy class and parameters
- BacktestEngineConfig: engine-level settings
- BacktestRunConfig: complete run specification

These configs are serializable to JSON, enabling reproducible experiments
and parameter sweeps.
"""

import logging
from typing import Any

from nautilus_trader.backtest.config import BacktestDataConfig
from nautilus_trader.backtest.config import BacktestEngineConfig
from nautilus_trader.backtest.config import BacktestRunConfig
from nautilus_trader.backtest.config import BacktestVenueConfig
from nautilus_trader.config import ImportableStrategyConfig
from nautilus_trader.config import LoggingConfig

logger = logging.getLogger(__name__)


def build_venue_config(
    name: str = "BINANCE",
    oms_type: str = "NETTING",
    account_type: str = "MARGIN",
    base_currency: str = "USDT",
    starting_balances: list[str] | None = None,
) -> BacktestVenueConfig:
    """
    Build a BacktestVenueConfig for a simulated exchange.

    Parameters
    ----------
    name : str
        Venue name (e.g., "BINANCE").
    oms_type : str
        Order management system type: "HEDGING" or "NETTING".
    account_type : str
        Account type: "CASH" or "MARGIN".
    base_currency : str
        Base currency for the account.
    starting_balances : list[str] or None
        Starting balances (e.g., ["1_000_000 USDT"]). Defaults to 1M USDT.

    Returns
    -------
    BacktestVenueConfig

    """
    if starting_balances is None:
        starting_balances = ["1_000_000 USDT"]

    config = BacktestVenueConfig(
        name=name,
        oms_type=oms_type,
        account_type=account_type,
        base_currency=base_currency,
        starting_balances=starting_balances,
    )
    logger.info("Built venue config: %s (%s, %s)", name, oms_type, account_type)
    return config


def build_data_config(
    catalog_path: str,
    data_cls: str = "nautilus_trader.model.data:TradeTick",
    instrument_id: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
) -> BacktestDataConfig:
    """
    Build a BacktestDataConfig specifying which data to load from the catalog.

    Parameters
    ----------
    catalog_path : str
        Absolute path to the ParquetDataCatalog.
    data_cls : str
        Fully qualified data class name (e.g., "nautilus_trader.model.data:TradeTick").
    instrument_id : str or None
        Instrument ID filter (e.g., "ETHUSDT-PERP.BINANCE").
    start_time : str or None
        Start time filter in ISO 8601 format.
    end_time : str or None
        End time filter in ISO 8601 format.

    Returns
    -------
    BacktestDataConfig

    """
    config = BacktestDataConfig(
        catalog_path=catalog_path,
        data_cls=data_cls,
        instrument_id=instrument_id,
        start_time=start_time,
        end_time=end_time,
    )
    logger.info(
        "Built data config: %s for %s",
        data_cls.split(":")[-1],
        instrument_id or "all instruments",
    )
    return config


def build_strategy_config(
    strategy_path: str = "src.strategies.ema_cross:EMACross",
    config_path: str = "src.strategies.ema_cross:EMACrossConfig",
    config: dict[str, Any] | None = None,
) -> ImportableStrategyConfig:
    """
    Build an ImportableStrategyConfig for declarative strategy instantiation.

    The BacktestNode uses fully qualified class paths to dynamically import
    and instantiate strategy classes from configuration alone.

    Parameters
    ----------
    strategy_path : str
        Fully qualified path to the Strategy class (module:ClassName).
    config_path : str
        Fully qualified path to the StrategyConfig class (module:ClassName).
    config : dict or None
        Strategy configuration parameters as a dictionary.

    Returns
    -------
    ImportableStrategyConfig

    """
    if config is None:
        config = {}

    importable = ImportableStrategyConfig(
        strategy_path=strategy_path,
        config_path=config_path,
        config=config,
    )
    logger.info("Built strategy config: %s", strategy_path.split(":")[-1])
    return importable


def build_backtest_configs(
    catalog_path: str,
    instrument_id: str = "ETHUSDT-PERP.BINANCE",
    venue_name: str = "BINANCE",
    starting_balances: list[str] | None = None,
    trade_size: str = "0.1",
    fast_ema_period: int = 10,
    slow_ema_period: int = 20,
    bar_type: str | None = None,
    start_time: str | None = None,
    end_time: str | None = None,
    log_level: str = "INFO",
) -> list[BacktestRunConfig]:
    """
    Build a complete list of BacktestRunConfig objects for BacktestNode.

    This is the main entry point for constructing backtest configurations.
    It assembles venue, data, strategy, and engine configs into a single
    BacktestRunConfig.

    Parameters
    ----------
    catalog_path : str
        Absolute path to the ParquetDataCatalog.
    instrument_id : str
        Instrument to trade.
    venue_name : str
        Exchange venue name.
    starting_balances : list[str] or None
        Starting account balances.
    trade_size : str
        Trade size per order (as a string for Decimal conversion).
    fast_ema_period : int
        Fast EMA period.
    slow_ema_period : int
        Slow EMA period.
    bar_type : str or None
        Bar type string. If None, defaults to trade tick data.
    start_time : str or None
        Backtest start time in ISO 8601 format.
    end_time : str or None
        Backtest end time in ISO 8601 format.
    log_level : str
        Logging level for the backtest engine.

    Returns
    -------
    list[BacktestRunConfig]
        A list containing one BacktestRunConfig ready for BacktestNode.

    """
    # Build venue configuration
    venue = build_venue_config(
        name=venue_name,
        starting_balances=starting_balances,
    )

    # Build data configuration
    data = build_data_config(
        catalog_path=catalog_path,
        data_cls="nautilus_trader.model.data:TradeTick",
        instrument_id=instrument_id,
        start_time=start_time,
        end_time=end_time,
    )

    # Determine bar type for the strategy
    if bar_type is None:
        bar_type = f"{instrument_id}-1-MINUTE-LAST-EXTERNAL"

    # Build strategy configuration
    strategy = build_strategy_config(
        strategy_path="src.strategies.ema_cross:EMACross",
        config_path="src.strategies.ema_cross:EMACrossConfig",
        config={
            "instrument_id": instrument_id,
            "bar_type": bar_type,
            "trade_size": trade_size,
            "fast_ema_period": fast_ema_period,
            "slow_ema_period": slow_ema_period,
        },
    )

    # Build engine configuration with the strategy
    engine = BacktestEngineConfig(
        strategies=[strategy],
        logging=LoggingConfig(log_level=log_level),
    )

    # Assemble the run configuration
    run_config = BacktestRunConfig(
        engine=engine,
        venues=[venue],
        data=[data],
    )

    logger.info(
        "Built backtest run config: %s on %s (EMA %d/%d)",
        instrument_id,
        venue_name,
        fast_ema_period,
        slow_ema_period,
    )

    return [run_config]
