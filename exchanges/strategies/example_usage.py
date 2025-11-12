"""
Exemple d'utilisation de l'architecture de stratégies
"""

import pandas as pd
import numpy as np
from exchanges.strategies import (
    StrategyFactory,
    SignalNotifier,
    LoggingSignalObserver,
    FilteringSignalObserver,
    StatisticsSignalObserver
)


def example_basic_strategy():
    """Exemple basique d'utilisation d'une stratégie."""
    print("=== Exemple: Stratégie Basique ===")
    
    # Créer une stratégie
    strategy = StrategyFactory.create('engulfing')
    
    # Créer des données de test
    dates = pd.date_range('2024-01-01', periods=100, freq='1h')
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(100) * 0.5)
    
    df = pd.DataFrame({
        'open': prices + np.random.randn(100) * 0.1,
        'high': prices + np.abs(np.random.randn(100) * 0.2),
        'low': prices - np.abs(np.random.randn(100) * 0.2),
        'close': prices,
        'volume': np.random.rand(100) * 1000
    }, index=dates)
    
    df['symbol'] = 'BTC/USDT'
    df['exchange_id'] = 'binance'
    
    # Générer un signal
    signal = strategy.generate_signal(df, current_index=len(df)-1)
    
    if signal:
        print(f"Signal généré: {signal.signal_type} pour {signal.symbol}")
        print(f"Force: {signal.strength:.2f}")
        print(f"Raison: {signal.reason}")
    else:
        print("Aucun signal généré")


def example_backtest():
    """Exemple de backtest."""
    print("\n=== Exemple: Backtest ===")
    
    # Créer une stratégie
    strategy = StrategyFactory.create('hammer_shooting_star')
    
    # Créer des données de test
    dates = pd.date_range('2024-01-01', periods=200, freq='1h')
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(200) * 0.5)
    
    df = pd.DataFrame({
        'open': prices + np.random.randn(200) * 0.1,
        'high': prices + np.abs(np.random.randn(200) * 0.2),
        'low': prices - np.abs(np.random.randn(200) * 0.2),
        'close': prices,
        'volume': np.random.rand(200) * 1000
    }, index=dates)
    
    df['symbol'] = 'ETH/USDT'
    df['exchange_id'] = 'binance'
    
    # Exécuter le backtest
    trades, equity_curve = strategy.backtest(df, initial_capital=10000.0)
    
    print(f"Nombre de trades: {len(trades)}")
    if trades:
        total_pnl = sum(t.pnl for t in trades)
        print(f"PnL total: {total_pnl:.2f}")
        print(f"Capital final: {equity_curve.iloc[-1]:.2f}")
        print(f"Rendement: {(equity_curve.iloc[-1] / 10000.0 - 1) * 100:.2f}%")


def example_observer_pattern():
    """Exemple d'utilisation du pattern Observer."""
    print("\n=== Exemple: Observer Pattern ===")
    
    # Créer le notificateur
    notifier = SignalNotifier()
    
    # Attacher des observateurs
    notifier.attach(LoggingSignalObserver())
    notifier.attach(FilteringSignalObserver(min_strength=0.6))
    
    stats_observer = StatisticsSignalObserver()
    notifier.attach(stats_observer)
    
    # Créer une stratégie
    strategy = StrategyFactory.create('combined_candlestick', params={'threshold': 0.5})
    
    # Créer des données de test
    dates = pd.date_range('2024-01-01', periods=50, freq='1h')
    np.random.seed(42)
    prices = 100 + np.cumsum(np.random.randn(50) * 0.5)
    
    df = pd.DataFrame({
        'open': prices + np.random.randn(50) * 0.1,
        'high': prices + np.abs(np.random.randn(50) * 0.2),
        'low': prices - np.abs(np.random.randn(50) * 0.2),
        'close': prices,
        'volume': np.random.rand(50) * 1000
    }, index=dates)
    
    df['symbol'] = 'SOL/USDT'
    df['exchange_id'] = 'binance'
    
    # Générer des signaux et notifier
    for i in range(10, len(df)):
        signal = strategy.generate_signal(df, current_index=i)
        if signal:
            notifier.notify(signal)
    
    # Afficher les statistiques
    stats = stats_observer.get_statistics()
    print(f"\nStatistiques des signaux:")
    print(f"Total: {stats['total_signals']}")
    print(f"BUY: {stats['buy_signals']}, SELL: {stats['sell_signals']}")
    print(f"Force moyenne: {stats['strength_distribution']}")


def example_list_strategies():
    """Exemple: Lister toutes les stratégies disponibles."""
    print("\n=== Stratégies Disponibles ===")
    
    strategies = StrategyFactory.list_strategies()
    print(f"Nombre de stratégies: {len(strategies)}")
    for strategy_name in strategies:
        print(f"  - {strategy_name}")


if __name__ == '__main__':
    example_basic_strategy()
    example_backtest()
    example_observer_pattern()
    example_list_strategies()

