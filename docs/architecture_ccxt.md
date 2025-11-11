# Architecture CCXT pour DispyCluster

## Vue d'ensemble

Cette architecture intègre CCXT (bibliothèque universelle pour les exchanges de cryptomonnaies) avec DispyCluster, permettant de distribuer les requêtes API sur un cluster de Raspberry Pi.

## Structure du projet

```
CryptoCluster/
├── exchanges/                    # Module d'exchanges CCXT
│   ├── __init__.py
│   ├── base_exchange.py         # Interface abstraite (Pattern Strategy)
│   ├── exchange_factory.py      # Factory pour créer des exchanges (Pattern Factory)
│   ├── exchange_manager.py      # Gestionnaire centralisé (Pattern Singleton)
│   ├── dispy_workers.py         # Workers exécutables sur les nœuds Dispy
│   ├── dispy_client.py          # Client pour orchestrer les tâches
│   └── example_usage.py         # Exemples d'utilisation
├── config/
│   ├── exchanges_config.py      # Configuration centralisée des exchanges
│   ├── dispy_config.py          # Configuration Dispy existante
│   └── ...
├── .env.example                 # Template pour les clés API
└── requirements.txt             # Dépendances Python
```

## Design Patterns utilisés

### 1. Factory Pattern (`exchange_factory.py`)

Le pattern Factory centralise la création des instances d'exchanges. Cela permet de:
- Unifier la création d'objets
- Charger automatiquement la configuration depuis les variables d'environnement
- Gérer les différences entre exchanges (passphrase, sandbox, etc.)

```python
from exchanges.exchange_factory import ExchangeFactory

exchange = ExchangeFactory.create('binance')
```

### 2. Singleton Pattern (`exchange_manager.py`)

Le gestionnaire d'exchanges est un singleton pour:
- Maintenir une instance unique partagée
- Centraliser la gestion des connexions
- Optimiser l'utilisation mémoire

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
exchange = manager.register_exchange('binance')
```

### 3. Strategy Pattern (`base_exchange.py`)

L'interface `BaseExchange` définit un contrat commun pour tous les exchanges:
- Abstraction des opérations (fetch_ticker, fetch_ohlcv, etc.)
- Implémentation concrète via `CCXTExchange`
- Facilite l'ajout de nouveaux types d'exchanges

## Architecture Dispy

### Workers (`dispy_workers.py`)

Les workers sont des fonctions autonomes exécutables sur les nœuds du cluster:

- `fetch_ticker_worker`: Récupère un ticker
- `fetch_ohlcv_worker`: Récupère des bougies OHLCV
- `fetch_orderbook_worker`: Récupère le carnet d'ordres
- `fetch_trades_worker`: Récupère les trades récents
- `fetch_multiple_tickers_worker`: Récupère plusieurs tickers en batch

Chaque worker:
1. Crée une instance d'exchange CCXT
2. Charge les marchés
3. Exécute l'opération
4. Retourne le résultat ou une erreur
5. Nettoie les ressources

### Client Dispy (`dispy_client.py`)

Le client orchestre la distribution des tâches:

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

with DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS) as client:
    result = client.fetch_ticker('binance', 'BTC/USDT')
```

## Configuration

### Variables d'environnement (`.env`)

Copier `.env.example` vers `.env` et remplir les clés API:

```bash
BINANCE_API_KEY=ta_cle_api
BINANCE_API_SECRET=ton_secret
COINBASE_API_KEY=...
```

### Configuration des exchanges (`config/exchanges_config.py`)

- Configuration par défaut (timeouts, retries, rate limiting)
- Configuration spécifique par exchange
- Liste des exchanges activés
- Symboles prioritaires
- Timeframes supportés

## Utilisation

### Mode local (sans cluster)

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
exchange = manager.register_exchange('binance')

ticker = exchange.fetch_ticker('BTC/USDT')
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=24)

manager.close_all()
```

### Mode cluster (avec Dispy)

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

client = DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS)
client.start()

# Distribuer les tâches sur le cluster
result = client.fetch_ticker('binance', 'BTC/USDT')
ohlcv_result = client.fetch_ohlcv('binance', 'BTC/USDT', '1h', limit=24)

client.stop()
```

### Multi-exchanges

```python
from exchanges.exchange_manager import ExchangeManager

manager = ExchangeManager()
manager.register_multiple(['binance', 'coinbasepro', 'kraken'])

# Comparer les prix entre exchanges
for exchange_id in manager.get_active_exchanges():
    exchange = manager.get_exchange(exchange_id)
    ticker = exchange.fetch_ticker('BTC/USDT')
    print(f"{exchange_id}: {ticker['last']}")
```

## Exchanges supportés

- Binance
- Coinbase Pro
- Kraken
- Bybit
- KuCoin
- OKX (OKEx)
- Bitget
- Gate.io
- Huobi
- BingX
- MEXC
- Et tous les autres exchanges supportés par CCXT

## Intégration avec RedisTimeSeries

Les données récupérées peuvent être stockées dans RedisTimeSeries:

```python
from exchanges.exchange_manager import ExchangeManager
from examples_redis_timeseries import ajouter_tick

manager = ExchangeManager()
exchange = manager.register_exchange('binance')

ticker = exchange.fetch_ticker('BTC/USDT')
ajouter_tick('BTC/USDT', ticker['last'], ticker['baseVolume'])
```

## Gestion des erreurs

- Tous les workers retournent un dictionnaire avec `success: bool`
- Les erreurs sont loggées et retournées dans le champ `error`
- Retry automatique configurable
- Timeouts configurables par type d'opération

## Performance

- Distribution des requêtes sur plusieurs nœuds Raspberry Pi
- Parallélisation des requêtes multiples
- Rate limiting automatique via CCXT
- Pool de connexions réutilisables

## Sécurité

- Clés API stockées dans `.env` (non committé dans Git)
- Support du sandbox/testnet pour les tests
- Pas de stockage des clés en clair dans le code
- Timeouts pour éviter les blocages

## Limitations et considérations

1. **Ressources Raspberry Pi**: Limiter le nombre de workers simultanés
2. **Rate limiting**: Respecter les limites des exchanges
3. **Mémoire**: Fermer les connexions après usage
4. **Réseau**: Vérifier la connectivité avant d'utiliser le cluster

## Prochaines étapes

- [ ] Intégration avec la base de données (RedisTimeSeries, InfluxDB)
- [ ] Système de cache pour réduire les appels API
- [ ] Monitoring et métriques (Prometheus/Grafana)
- [ ] Webhooks pour les événements en temps réel
- [ ] Trading automatique (nécessite des clés API avec permissions)

