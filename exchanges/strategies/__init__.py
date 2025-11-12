"""
Module de stratégies de trading avec design patterns
"""

from .base_strategy import BaseStrategy, Signal, Trade
from .strategy_factory import StrategyFactory, create_strategy
from .signal_observer import (
    SignalObserver,
    SignalNotifier,
    TradingSignalObserver,
    LoggingSignalObserver,
    FilteringSignalObserver,
    StatisticsSignalObserver
)
from .candlestick_patterns import (
    Candlestick,
    CandlestickPatternDetector
)
from .candlestick_strategies import (
    EngulfingStrategy,
    HammerShootingStarStrategy,
    ThreeSoldiersCrowsStrategy,
    CombinedCandlestickStrategy
)

__all__ = [
    # Base
    'BaseStrategy',
    'Signal',
    'Trade',
    
    # Factory
    'StrategyFactory',
    'create_strategy',
    
    # Observer
    'SignalObserver',
    'SignalNotifier',
    'TradingSignalObserver',
    'LoggingSignalObserver',
    'FilteringSignalObserver',
    'StatisticsSignalObserver',
    
    # Candlestick
    'Candlestick',
    'CandlestickPatternDetector',
    
    # Strategies
    'EngulfingStrategy',
    'HammerShootingStarStrategy',
    'ThreeSoldiersCrowsStrategy',
    'CombinedCandlestickStrategy',
]

