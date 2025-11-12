# Architecture du Module Exchanges

## Vue d'Ensemble

Le module `exchanges` est organisé en plusieurs couches pour une séparation claire des responsabilités.

## Structure des Dossiers

```
exchanges/
├── core/                    # Couche de base (exchanges CCXT)
│   ├── __init__.py
│   ├── base_exchange.py     # Interface abstraite
│   ├── exchange_factory.py  # Factory Pattern
│   └── exchange_manager.py  # Singleton Manager
│
├── workers/                 # Workers Dispy
│   ├── __init__.py
│   ├── base_worker.py      # Utilitaires communs
│   ├── fetch_workers.py    # Workers pour fetch (ticker, OHLCV, etc.)
│   ├── storage_workers.py  # Workers pour stockage (Redis/InfluxDB)
│   ├── strategy_workers.py # Workers pour stratégies (ancien dispy_strategy_workers)
│   └── trading_workers.py  # Workers pour trading (ancien dispy_trading_workers)
│
├── strategies/              # Stratégies de trading (déjà organisé)
│   ├── __init__.py
│   ├── base_strategy.py
│   ├── strategy_factory.py
│   ├── candlestick_patterns.py
│   ├── candlestick_strategies.py
│   └── ...
│
├── trading/                 # Gestion du trading
│   ├── __init__.py
│   ├── position_manager.py  # Gestion des positions
│   └── order_manager.py     # Gestion des ordres (futur)
│
├── analysis/                # Analyse et détection
│   ├── __init__.py
│   └── arbitrage_detector.py
│
├── orchestration/           # Orchestration distribuée
│   ├── __init__.py
│   ├── dispy_client.py     # Client Dispy
│   └── distributed_collector.py # Orchestrateur principal
│
├── utils/                   # Utilitaires
│   ├── __init__.py
│   └── helpers.py
│
├── examples/                # Exemples d'utilisation
│   ├── __init__.py
│   └── distributed_usage.py
│
└── __init__.py              # Point d'entrée du module
```

## Flux de Dépendances

```
core/
  ├── base_exchange.py (indépendant)
  ├── exchange_factory.py → base_exchange
  └── exchange_manager.py → exchange_factory, base_exchange

workers/
  ├── base_worker.py (indépendant)
  ├── fetch_workers.py → base_worker
  ├── storage_workers.py → base_worker
  ├── strategy_workers.py → base_worker, strategies
  └── trading_workers.py → base_worker, core

strategies/ (indépendant)

trading/
  ├── position_manager.py (indépendant)
  └── order_manager.py → core

analysis/
  └── arbitrage_detector.py → core

orchestration/
  ├── dispy_client.py → workers
  └── distributed_collector.py → dispy_client, workers, analysis

utils/ (indépendant)

examples/ → orchestration
```

## Principes d'Architecture

### 1. Séparation des Responsabilités

- **Core** : Gestion des exchanges CCXT (création, configuration)
- **Workers** : Tâches distribuées (fetch, stockage, calculs)
- **Strategies** : Logique de trading (patterns, indicateurs)
- **Trading** : Gestion des positions et ordres
- **Analysis** : Détection d'opportunités (arbitrage)
- **Orchestration** : Coordination des tâches distribuées

### 2. Pattern Factory

- `ExchangeFactory` : Création d'exchanges
- `StrategyFactory` : Création de stratégies

### 3. Pattern Singleton

- `ExchangeManager` : Instance unique pour gérer tous les exchanges

### 4. Pattern Strategy

- `BaseStrategy` : Interface pour toutes les stratégies
- `BaseExchange` : Interface pour tous les exchanges

### 5. Pattern Observer

- `SignalNotifier` : Système de signaux pour les stratégies

## Migration

Les fichiers existants seront réorganisés progressivement :

1. Créer les nouveaux dossiers
2. Déplacer les fichiers dans les bons dossiers
3. Mettre à jour les imports
4. Tester les dépendances
5. Supprimer les anciens fichiers

