# Module de Stratégies de Trading

Architecture modulaire avec design patterns pour les stratégies de trading.

## Design Patterns Utilisés

### 1. Strategy Pattern
Chaque stratégie hérite de `BaseStrategy` et implémente:
- `generate_signal()`: Génère un signal de trading
- `backtest()`: Exécute un backtest

### 2. Factory Pattern
`StrategyFactory` permet de créer des stratégies de manière centralisée:
```python
from exchanges.strategies import StrategyFactory

strategy = StrategyFactory.create('engulfing', params={'threshold': 0.6})
```

### 3. Observer Pattern
Système de signaux avec observateurs:
- `SignalNotifier`: Notifie les observateurs
- `SignalObserver`: Interface pour les observateurs
- Implémentations: `TradingSignalObserver`, `LoggingSignalObserver`, etc.

## Stratégies Disponibles

### Stratégies basées sur chandelles

1. **EngulfingStrategy**
   - Détecte les patterns Bullish/Bearish Engulfing
   - Signal haussier quand une chandelle haussière englobe la précédente baissière
   - Signal baissier quand une chandelle baissière englobe la précédente haussière

2. **HammerShootingStarStrategy**
   - Détecte les patterns Hammer (marteau) et Shooting Star (étoile filante)
   - Hammer = signal haussier
   - Shooting Star = signal baissier

3. **ThreeSoldiersCrowsStrategy**
   - Détecte Three White Soldiers (trois soldats blancs) = signal haussier fort
   - Détecte Three Black Crows (trois corbeaux noirs) = signal baissier fort

4. **CombinedCandlestickStrategy**
   - Combine plusieurs patterns de chandelles
   - Génère un signal basé sur la force combinée des patterns détectés
   - Paramètres: `threshold` (seuil de force minimum)

## Patterns de Chandelles Détectés

- **Doji**: Indécision
- **Hammer**: Signal haussier
- **Shooting Star**: Signal baissier
- **Bullish/Bearish Engulfing**: Engloutissement
- **Three White Soldiers**: Trois soldats blancs (haussier)
- **Three Black Crows**: Trois corbeaux noirs (baissier)
- **Marubozu**: Chandelle sans ombres
- **Spinning Top**: Indécision
- **Hanging Man**: Signal baissier
- **Inverted Hammer**: Signal haussier potentiel

## Utilisation

### Créer et utiliser une stratégie

```python
from exchanges.strategies import StrategyFactory
import pandas as pd

# Créer une stratégie
strategy = StrategyFactory.create('engulfing')

# Générer un signal
df = pd.DataFrame(...)  # Données OHLCV
signal = strategy.generate_signal(df, current_index=len(df)-1)

if signal and signal.signal_type == 'BUY':
    print(f"Signal d'achat pour {signal.symbol} (force: {signal.strength})")
```

### Utiliser le système d'observateurs

```python
from exchanges.strategies import SignalNotifier, LoggingSignalObserver, TradingSignalObserver

# Créer le notificateur
notifier = SignalNotifier()

# Attacher des observateurs
notifier.attach(LoggingSignalObserver())

def execute_trade(signal):
    # Logique d'exécution du trade
    pass

notifier.attach(TradingSignalObserver(execute_trade))

# Générer et notifier un signal
signal = strategy.generate_signal(df, current_index)
if signal:
    notifier.notify(signal)
```

### Exécuter un backtest

```python
# Exécuter un backtest
trades, equity_curve = strategy.backtest(df, initial_capital=10000.0)

# Analyser les résultats
print(f"Nombre de trades: {len(trades)}")
print(f"PnL total: {equity_curve.iloc[-1] - 10000.0}")
```

### Utiliser avec Dispy

```python
from exchanges.strategies.dispy_strategy_worker import execute_strategy_worker

result = execute_strategy_worker(
    exchange_id='binance',
    symbol='BTC/USDT',
    strategy_name='engulfing',
    timeframe='1h',
    lookback=100
)

if result['success'] and result['signal']:
    print(f"Signal: {result['signal']['signal_type']}")
```

## Ajouter une Nouvelle Stratégie

1. Créer une classe héritant de `BaseStrategy`:
```python
from exchanges.strategies import BaseStrategy, Signal

class MyStrategy(BaseStrategy):
    def __init__(self, params=None):
        super().__init__('MyStrategy', params)
    
    def generate_signal(self, df, current_index):
        # Logique de génération de signal
        return Signal(...)
    
    def backtest(self, df, initial_capital):
        # Logique de backtest
        return trades, equity_curve
```

2. Enregistrer dans la factory:
```python
from exchanges.strategies import StrategyFactory

StrategyFactory.register_strategy('my_strategy', MyStrategy)
```

## Architecture

```
exchanges/strategies/
├── __init__.py              # Exports principaux
├── base_strategy.py         # Classe de base (Strategy Pattern)
├── strategy_factory.py      # Factory Pattern
├── signal_observer.py       # Observer Pattern
├── candlestick_patterns.py  # Détection de patterns
├── candlestick_strategies.py # Stratégies basées sur chandelles
├── dispy_strategy_worker.py # Workers Dispy
└── README.md                # Documentation
```

