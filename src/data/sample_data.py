"""
Sample data generation for demonstration purposes.

Generates synthetic trade tick data that can be wrangled and loaded into a
ParquetDataCatalog for backtesting. In production, real market data would be
sourced from data providers such as Databento or Tardis.
"""

import logging
from datetime import datetime
from datetime import timezone

import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


def generate_sample_trade_data(
    symbol: str = "ETHUSDT-PERP",
    start: str = "2024-01-01",
    end: str = "2024-01-31",
    freq: str = "1min",
    base_price: float = 2300.0,
    volatility: float = 0.001,
    seed: int = 42,
) -> pd.DataFrame:
    """
    Generate synthetic trade tick data for backtesting demonstration.

    Creates a DataFrame with price, quantity, and trade_id columns suitable
    for processing by NautilusTrader's TradeTickDataWrangler.

    Parameters
    ----------
    symbol : str
        Instrument symbol (for logging purposes).
    start : str
        Start date as ISO format string.
    end : str
        End date as ISO format string.
    freq : str
        Frequency of trade ticks (e.g., "1min", "5s").
    base_price : float
        Starting price level.
    volatility : float
        Price volatility per step (as a fraction).
    seed : int
        Random seed for reproducibility.

    Returns
    -------
    pd.DataFrame
        DataFrame with columns ['price', 'quantity', 'trade_id'] and a
        UTC-localized DatetimeIndex.

    """
    rng = np.random.default_rng(seed)
    timestamps = pd.date_range(start=start, end=end, freq=freq, tz=timezone.utc)
    n = len(timestamps)

    # Generate random walk for prices
    returns = rng.normal(0, volatility, n)
    prices = base_price * np.exp(np.cumsum(returns))

    # Generate random trade volumes
    quantities = rng.uniform(0.01, 2.0, n).round(4)

    df = pd.DataFrame(
        {
            "price": prices.round(2),
            "quantity": quantities,
            "trade_id": [str(i) for i in range(n)],
        },
        index=timestamps,
    )

    logger.info(
        "Generated %d sample trade ticks for %s (%s to %s)",
        n,
        symbol,
        start,
        end,
    )

    return df
