"""
Data catalog preparation for BacktestNode.

Handles creating a ParquetDataCatalog and populating it with instruments and
market data. The catalog serves as the data source for all BacktestNode
configurations.
"""

import logging
import shutil
from pathlib import Path

import pandas as pd

from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.instruments import CurrencyPair
from nautilus_trader.persistence.catalog.parquet import ParquetDataCatalog
from nautilus_trader.persistence.wranglers import TradeTickDataWrangler
from nautilus_trader.test_kit.providers import TestInstrumentProvider

logger = logging.getLogger(__name__)


def get_instrument(instrument_id: str) -> CurrencyPair:
    """
    Retrieve a test instrument by its ID string.

    Uses NautilusTrader's TestInstrumentProvider to get pre-configured
    instrument definitions. Supports common crypto pairs on Binance.

    Parameters
    ----------
    instrument_id : str
        Instrument identifier string (e.g., "ETHUSDT-PERP.BINANCE").

    Returns
    -------
    CurrencyPair
        The instrument definition.

    Raises
    ------
    ValueError
        If the instrument ID is not recognized.

    """
    instrument_map = {
        "ETHUSDT-PERP.BINANCE": TestInstrumentProvider.ethusdt_perp_binance,
        "BTCUSDT-PERP.BINANCE": TestInstrumentProvider.btcusdt_perp_binance,
    }

    provider_fn = instrument_map.get(instrument_id)
    if provider_fn is None:
        raise ValueError(
            f"Unsupported instrument_id '{instrument_id}'. "
            f"Available: {list(instrument_map.keys())}"
        )
    return provider_fn()


def prepare_catalog(
    catalog_path: str,
    instrument_id: str,
    trade_data: pd.DataFrame,
    clear_existing: bool = True,
) -> ParquetDataCatalog:
    """
    Create and populate a ParquetDataCatalog with instrument and trade data.

    This function:
    1. Creates (or clears) the catalog directory
    2. Initializes a ParquetDataCatalog
    3. Writes instrument definitions
    4. Wrangles raw trade data into NautilusTrader TradeTick objects
    5. Writes the trade ticks to the catalog

    Parameters
    ----------
    catalog_path : str
        Absolute path for the data catalog directory.
    instrument_id : str
        Instrument identifier (e.g., "ETHUSDT-PERP.BINANCE").
    trade_data : pd.DataFrame
        Trade data with columns ['price', 'quantity', 'trade_id'] and
        a UTC-localized DatetimeIndex.
    clear_existing : bool, default True
        Whether to remove an existing catalog at the path before creating.

    Returns
    -------
    ParquetDataCatalog
        The populated data catalog instance.

    """
    path = Path(catalog_path)

    if clear_existing and path.exists():
        shutil.rmtree(path)
        logger.info("Cleared existing catalog at %s", catalog_path)

    path.mkdir(parents=True, exist_ok=True)

    # Initialize the catalog
    catalog = ParquetDataCatalog(path=str(path.resolve()))
    logger.info("Initialized ParquetDataCatalog at %s", catalog_path)

    # Get and write the instrument definition
    instrument = get_instrument(instrument_id)
    catalog.write_data([instrument])
    logger.info("Wrote instrument: %s", instrument.id)

    # Wrangle raw trade data into NautilusTrader TradeTick objects
    wrangler = TradeTickDataWrangler(instrument=instrument)
    ticks = wrangler.process(trade_data)
    logger.info("Wrangled %d trade ticks", len(ticks))

    # Write trade ticks to the catalog
    catalog.write_data(ticks)
    logger.info("Wrote %d trade ticks to catalog", len(ticks))

    return catalog
