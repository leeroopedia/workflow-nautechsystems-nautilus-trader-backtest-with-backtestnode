"""
EMA Crossover strategy for backtesting demonstration.

This strategy enters long when the fast EMA crosses above the slow EMA,
and enters short when the fast EMA crosses below. It uses market orders
and manages position lifecycle through NautilusTrader's event-driven system.

Note: This is a demonstration strategy with no alpha advantage. It is not
intended for live trading with real money.
"""

from decimal import Decimal

from nautilus_trader.config import PositiveInt
from nautilus_trader.config import StrategyConfig
from nautilus_trader.core.correctness import PyCondition
from nautilus_trader.indicators import ExponentialMovingAverage
from nautilus_trader.model.data import Bar
from nautilus_trader.model.data import BarType
from nautilus_trader.model.enums import OrderSide
from nautilus_trader.model.enums import TimeInForce
from nautilus_trader.model.identifiers import InstrumentId
from nautilus_trader.model.instruments import Instrument
from nautilus_trader.model.objects import Quantity
from nautilus_trader.model.orders import MarketOrder
from nautilus_trader.trading.strategy import Strategy


class EMACrossConfig(StrategyConfig, frozen=True):
    """
    Configuration for the EMA Crossover strategy.

    Parameters
    ----------
    instrument_id : InstrumentId
        The instrument ID to trade.
    bar_type : BarType
        The bar type to subscribe to (e.g., "BTCUSDT-PERP.BINANCE-1-MINUTE-LAST-EXTERNAL").
    trade_size : Decimal
        The position size per trade.
    fast_ema_period : PositiveInt, default 10
        The fast EMA lookback period.
    slow_ema_period : PositiveInt, default 20
        The slow EMA lookback period.
    close_positions_on_stop : bool, default True
        Whether to close all open positions when the strategy stops.

    """

    instrument_id: InstrumentId
    bar_type: BarType
    trade_size: Decimal
    fast_ema_period: PositiveInt = 10
    slow_ema_period: PositiveInt = 20
    close_positions_on_stop: bool = True


class EMACross(Strategy):
    """
    EMA Crossover strategy.

    Enters long when the fast EMA crosses above the slow EMA. Enters short
    when the fast EMA crosses below the slow EMA. Reverses positions on
    signal changes.

    Parameters
    ----------
    config : EMACrossConfig
        The strategy configuration.

    Raises
    ------
    ValueError
        If fast_ema_period >= slow_ema_period.

    """

    def __init__(self, config: EMACrossConfig) -> None:
        PyCondition.is_true(
            config.fast_ema_period < config.slow_ema_period,
            f"fast_ema_period ({config.fast_ema_period}) must be less than "
            f"slow_ema_period ({config.slow_ema_period})",
        )
        super().__init__(config)

        self.instrument: Instrument | None = None
        self.fast_ema = ExponentialMovingAverage(config.fast_ema_period)
        self.slow_ema = ExponentialMovingAverage(config.slow_ema_period)

    def on_start(self) -> None:
        """Subscribe to bar data and register indicators on strategy start."""
        self.instrument = self.cache.instrument(self.config.instrument_id)
        if self.instrument is None:
            self.log.error(f"Could not find instrument for {self.config.instrument_id}")
            self.stop()
            return

        # Register indicators so they auto-update on each new bar
        self.register_indicator_for_bars(self.config.bar_type, self.fast_ema)
        self.register_indicator_for_bars(self.config.bar_type, self.slow_ema)

        # Subscribe to bar data stream
        self.subscribe_bars(self.config.bar_type)

    def on_bar(self, bar: Bar) -> None:
        """
        Process a new bar and generate trading signals.

        Waits for both EMA indicators to initialize before generating signals.
        Enters long when fast EMA >= slow EMA, enters short when fast EMA < slow EMA.
        Closes existing positions before reversing direction.
        """
        self.log.info(repr(bar))

        if not self.indicators_initialized():
            self.log.info(
                f"Waiting for indicators to warm up "
                f"[{self.cache.bar_count(self.config.bar_type)}]",
            )
            return

        if bar.is_single_price():
            return

        # BUY signal: fast EMA above slow EMA
        if self.fast_ema.value >= self.slow_ema.value:
            if self.portfolio.is_flat(self.config.instrument_id):
                self._submit_buy()
            elif self.portfolio.is_net_short(self.config.instrument_id):
                self.close_all_positions(self.config.instrument_id)
                self._submit_buy()

        # SELL signal: fast EMA below slow EMA
        elif self.fast_ema.value < self.slow_ema.value:
            if self.portfolio.is_flat(self.config.instrument_id):
                self._submit_sell()
            elif self.portfolio.is_net_long(self.config.instrument_id):
                self.close_all_positions(self.config.instrument_id)
                self._submit_sell()

    def _submit_buy(self) -> None:
        """Create and submit a market buy order."""
        order: MarketOrder = self.order_factory.market(
            instrument_id=self.config.instrument_id,
            order_side=OrderSide.BUY,
            quantity=self.instrument.make_qty(self.config.trade_size),
            time_in_force=TimeInForce.GTC,
        )
        self.submit_order(order)

    def _submit_sell(self) -> None:
        """Create and submit a market sell order."""
        order: MarketOrder = self.order_factory.market(
            instrument_id=self.config.instrument_id,
            order_side=OrderSide.SELL,
            quantity=self.instrument.make_qty(self.config.trade_size),
            time_in_force=TimeInForce.GTC,
        )
        self.submit_order(order)

    def on_stop(self) -> None:
        """Cancel open orders and optionally close positions on strategy stop."""
        self.cancel_all_orders(self.config.instrument_id)
        if self.config.close_positions_on_stop:
            self.close_all_positions(self.config.instrument_id)
        self.unsubscribe_bars(self.config.bar_type)

    def on_reset(self) -> None:
        """Reset EMA indicators."""
        self.fast_ema.reset()
        self.slow_ema.reset()
