# Guide de Migration - Réorganisation du Module Exchanges

## Changements de Structure

### Avant

```
exchanges/
├── base_exchange.py
├── exchange_factory.py
├── exchange_manager.py
├── dispy_workers.py
├── dispy_storage_workers.py
├── dispy_strategy_workers.py
├── dispy_trading_workers.py
├── dispy_client.py
├── distributed_collector.py
├── position_manager.py
├── arbitrage_detector.py
└── ...
```

### Après

```
exchanges/
├── core/                    # Gestion des exchanges CCXT
│   ├── base_exchange.py
│   ├── exchange_factory.py
│   └── exchange_manager.py
├── workers/                 # Workers Dispy
│   ├── base_worker.py
│   ├── fetch_workers.py
│   ├── storage_workers.py
│   ├── strategy_workers.py
│   └── trading_workers.py
├── trading/                 # Gestion du trading
│   └── position_manager.py
├── analysis/                # Analyse
│   └── arbitrage_detector.py
├── orchestration/           # Orchestration
│   ├── dispy_client.py
│   └── distributed_collector.py
└── ...
```

## Mise à Jour des Imports

### Core Exchanges

**Avant** :
```python
from exchanges.base_exchange import BaseExchange
from exchanges.exchange_factory import ExchangeFactory
from exchanges.exchange_manager import ExchangeManager
```

**Après** :
```python
from exchanges.core import BaseExchange, ExchangeFactory, ExchangeManager
# ou
from exchanges.core.base_exchange import BaseExchange
from exchanges.core.exchange_factory import ExchangeFactory
from exchanges.core.exchange_manager import ExchangeManager
```

### Workers

**Avant** :
```python
from exchanges.dispy_workers import fetch_ticker_worker
from exchanges.dispy_storage_workers import collect_ticker_worker
from exchanges.dispy_strategy_workers import calculate_indicator_worker
from exchanges.dispy_trading_workers import create_order_worker
```

**Après** :
```python
from exchanges.workers import (
    fetch_ticker_worker,           # fetch_workers
    collect_ticker_worker,        # storage_workers
    calculate_indicator_worker,   # strategy_workers
    create_order_worker           # trading_workers
)
```

### Trading

**Avant** :
```python
from exchanges.position_manager import PositionManager
```

**Après** :
```python
from exchanges.trading import PositionManager
# ou
from exchanges.trading.position_manager import PositionManager
```

### Analysis

**Avant** :
```python
from exchanges.arbitrage_detector import ArbitrageDetector
```

**Après** :
```python
from exchanges.analysis import ArbitrageDetector
# ou
from exchanges.analysis.arbitrage_detector import ArbitrageDetector
```

### Orchestration

**Avant** :
```python
from exchanges.dispy_client import DispyExchangeClient
from exchanges.distributed_collector import DistributedCollector
```

**Après** :
```python
from exchanges.orchestration import DispyExchangeClient, DistributedCollector
# ou
from exchanges.orchestration.dispy_client import DispyExchangeClient
from exchanges.orchestration.distributed_collector import DistributedCollector
```

## Fichiers à Mettre à Jour

### Fichiers Principaux

1. **`exchanges/__init__.py`** - Mettre à jour les imports
2. **`exchanges/dispy_client.py`** - Mettre à jour les imports workers
3. **`exchanges/distributed_collector.py`** - Mettre à jour tous les imports
4. **`start_collector.py`** - Mettre à jour les imports

### Fichiers de Configuration

- Aucun changement nécessaire (utilisent les imports via `exchanges`)

## Compatibilité Temporaire

Pour faciliter la migration, les anciens imports continueront de fonctionner via des redirections dans `__init__.py` :

```python
# Dans exchanges/__init__.py
from .core import BaseExchange, ExchangeFactory, ExchangeManager
from .workers import *  # Tous les workers
from .trading import PositionManager
from .analysis import ArbitrageDetector
from .orchestration import DispyExchangeClient, DistributedCollector

# Redirections pour compatibilité
import sys
from . import core, workers, trading, analysis, orchestration

# Permettre les anciens imports
sys.modules['exchanges.base_exchange'] = core.base_exchange
sys.modules['exchanges.exchange_factory'] = core.exchange_factory
sys.modules['exchanges.exchange_manager'] = core.exchange_manager
# etc.
```

## Plan de Migration

1. ✅ Créer la nouvelle structure de dossiers
2. ✅ Déplacer les fichiers core
3. ✅ Créer les nouveaux fichiers workers
4. ⏳ Déplacer les fichiers storage/strategy/trading workers
5. ⏳ Mettre à jour tous les imports
6. ⏳ Tester les dépendances
7. ⏳ Supprimer les anciens fichiers
8. ⏳ Mettre à jour la documentation

## Notes

- Les fichiers `dispy_storage_wrapper.py` peut être supprimé après migration
- Les fichiers `dispy_workers.py` sera remplacé par `workers/fetch_workers.py`
- Tous les workers utilisent maintenant `base_worker.py` pour les utilitaires communs

