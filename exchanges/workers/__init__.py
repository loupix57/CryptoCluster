"""
Module workers : Workers Dispy pour tâches distribuées
"""

# Workers de base (fetch)
from .fetch_workers import (
    fetch_ticker_worker,
    fetch_ohlcv_worker,
    fetch_orderbook_worker,
    fetch_trades_worker
)

# Workers de stockage
from .storage_workers import (
    collect_ticker_worker,
    collect_trades_worker,
    sync_redis_to_influx_worker,
    calculate_candles_worker
)

# Workers de stratégies (ancien dispy_strategy_workers)
from .strategy_workers import (
    calculate_indicator_worker,
    backtest_strategy_worker
)

# Workers de trading
from .trading_workers import (
    create_order_worker,
    cancel_order_worker,
    fetch_order_worker,
    fetch_open_orders_worker,
    execute_signal_worker
)

__all__ = [
    # Fetch workers
    'fetch_ticker_worker',
    'fetch_ohlcv_worker',
    'fetch_orderbook_worker',
    'fetch_trades_worker',
    # Storage workers
    'collect_ticker_worker',
    'collect_trades_worker',
    'sync_redis_to_influx_worker',
    'calculate_candles_worker',
    # Strategy workers
    'calculate_indicator_worker',
    'backtest_strategy_worker',
    # Trading workers
    'create_order_worker',
    'cancel_order_worker',
    'fetch_order_worker',
    'fetch_open_orders_worker',
    'execute_signal_worker',
]

