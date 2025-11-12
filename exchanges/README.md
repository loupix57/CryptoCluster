# Module Exchanges - Documentation

## Vue d'Ensemble

Le module `exchanges` gère toutes les interactions avec les exchanges de cryptomonnaies via CCXT, ainsi que la collecte, le stockage et l'analyse distribuée des données.

## Structure Actuelle

```
exchanges/
├── core/                    # Gestion des exchanges CCXT
│   ├── base_exchange.py     # Interface abstraite
│   ├── exchange_factory.py  # Factory Pattern
│   └── exchange_manager.py  # Singleton Manager
│
├── workers/                 # Workers Dispy (en cours de réorganisation)
│   ├── base_worker.py      # Utilitaires communs
│   ├── fetch_workers.py    # Workers pour fetch
│   └── ...
│
├── strategies/              # Stratégies de trading
│   ├── base_strategy.py
│   ├── strategy_factory.py
│   ├── candlestick_patterns.py
│   └── ...
│
├── trading/                 # Gestion du trading
│   └── position_manager.py
│
├── analysis/                # Analyse
│   └── arbitrage_detector.py
│
├── orchestration/           # Orchestration
│   ├── dispy_client.py
│   └── distributed_collector.py
│
└── examples/                # Exemples
    └── ...
```

## Fichiers à Migrer

### Fichiers Core (✅ Déjà déplacés)
- `base_exchange.py` → `core/base_exchange.py`
- `exchange_factory.py` → `core/exchange_factory.py`
- `exchange_manager.py` → `core/exchange_manager.py`

### Fichiers Workers (⏳ En cours)
- `dispy_workers.py` → `workers/fetch_workers.py` (partiellement fait)
- `dispy_storage_workers.py` → `workers/storage_workers.py`
- `dispy_strategy_workers.py` → `workers/strategy_workers.py`
- `dispy_trading_workers.py` → `workers/trading_workers.py`

### Fichiers Trading (✅ Déjà déplacés)
- `position_manager.py` → `trading/position_manager.py`

### Fichiers Analysis (✅ Déjà déplacés)
- `arbitrage_detector.py` → `analysis/arbitrage_detector.py`

### Fichiers Orchestration (⏳ À déplacer)
- `dispy_client.py` → `orchestration/dispy_client.py`
- `distributed_collector.py` → `orchestration/distributed_collector.py`

### Fichiers Examples (⏳ À déplacer)
- `example_distributed_usage.py` → `examples/distributed_usage.py`
- `list_all_exchanges.py` → `examples/list_all_exchanges.py`

## Imports Recommandés

### Core
```python
from exchanges.core import BaseExchange, ExchangeFactory, ExchangeManager
```

### Workers
```python
from exchanges.workers import (
    fetch_ticker_worker,
    collect_ticker_worker,
    calculate_indicator_worker,
    create_order_worker
)
```

### Trading
```python
from exchanges.trading import PositionManager
```

### Analysis
```python
from exchanges.analysis import ArbitrageDetector
```

### Orchestration
```python
from exchanges.orchestration import DispyExchangeClient, DistributedCollector
```

## Documentation

- **[ARCHITECTURE.md](ARCHITECTURE.md)** - Architecture détaillée
- **[MIGRATION.md](MIGRATION.md)** - Guide de migration des imports

## Notes

⚠️ **Migration en cours** : Certains fichiers sont encore à l'ancien emplacement pour maintenir la compatibilité. Voir `MIGRATION.md` pour les détails.

