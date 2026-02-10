"""
Data loading and catalog preparation utilities.
"""

from src.data.catalog_setup import prepare_catalog
from src.data.sample_data import generate_sample_trade_data

__all__ = ["prepare_catalog", "generate_sample_trade_data"]
