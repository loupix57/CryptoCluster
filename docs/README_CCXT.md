# Intégration CCXT pour CryptoCluster

Architecture complète pour intégrer CCXT (bibliothèque universelle pour exchanges crypto) avec DispyCluster sur Raspberry Pi.

## Installation

### 1. Activer l'environnement conda

```powershell
conda activate dispycluster
```

### 2. Installer les dépendances

```powershell
pip install -r requirements.txt
```

### 3. Configuration des clés API

Copier le fichier `env_example.txt` vers `.env`:

```powershell
copy env_example.txt .env
```

Puis éditer `.env` et remplir tes clés API pour les exchanges que tu veux utiliser.

**Important**: Ne jamais committer le fichier `.env` avec tes vraies clés !

## Structure du projet

```
exchanges/
├── base_exchange.py         # Interface abstraite (Strategy Pattern)
├── exchange_factory.py      # Factory pour créer des exchanges
├── exchange_manager.py      # Gestionnaire centralisé (Singleton)
├── dispy_workers.py         # Workers pour le cluster Dispy
├── dispy_client.py          # Client pour orchestrer les tâches
└── example_usage.py         # Exemples d'utilisation

config/
└── exchanges_config.py      # Configuration centralisée

docs/
└── architecture_ccxt.md     # Documentation détaillée de l'architecture
```

## Utilisation rapide

### Mode local (sans cluster)

```python
from exchanges.exchange_manager import ExchangeManager

# Créer le manager
manager = ExchangeManager()

# Enregistrer un exchange
exchange = manager.register_exchange('binance')

# Récupérer un ticker
ticker = exchange.fetch_ticker('BTC/USDT')
print(f"Prix BTC/USDT: {ticker['last']}")

# Récupérer des bougies
ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1h', limit=24)
print(f"Récupéré {len(ohlcv)} bougies")

# Fermer les connexions
manager.close_all()
```

### Mode cluster (avec Dispy)

```python
from exchanges.dispy_client import DispyExchangeClient
from config.config_templates import DEFAULT_WORKERS

# Créer le client avec les nœuds du cluster
client = DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS)

# Démarrer le cluster
client.start()

# Distribuer les tâches
result = client.fetch_ticker('binance', 'BTC/USDT')
if result.get('success'):
    print(f"Prix: {result['data']['last']}")

# Arrêter le cluster
client.stop()
```

### Utilisation avec context manager

```python
with DispyExchangeClient(cluster_nodes=DEFAULT_WORKERS) as client:
    result = client.fetch_ticker('binance', 'BTC/USDT')
    ohlcv = client.fetch_ohlcv('binance', 'BTC/USDT', '1h', limit=100)
```

## Exchanges supportés

Tous les exchanges supportés par CCXT, notamment:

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
- Et bien d'autres...

## Exemples

Voir `exchanges/example_usage.py` pour des exemples complets:

- Manager local
- Client Dispy
- Multi-exchanges
- Batch OHLCV

Pour exécuter les exemples:

```powershell
python exchanges/example_usage.py
```

## Architecture

L'architecture utilise plusieurs design patterns:

1. **Factory Pattern**: Pour créer des instances d'exchanges
2. **Singleton Pattern**: Pour le gestionnaire centralisé
3. **Strategy Pattern**: Pour abstraire les opérations communes

Voir `docs/architecture_ccxt.md` pour plus de détails.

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

## Configuration

### Variables d'environnement

Voir `env_example.txt` pour la liste complète des variables.

Principales variables:
- `BINANCE_API_KEY`, `BINANCE_API_SECRET`
- `COINBASE_API_KEY`, `COINBASE_API_SECRET`, `COINBASE_PASSPHRASE`
- `API_TIMEOUT`: Timeout par défaut (secondes)
- `API_MAX_RETRIES`: Nombre de tentatives
- `ENABLED_EXCHANGES`: Liste des exchanges activés

### Configuration des exchanges

Éditer `config/exchanges_config.py` pour:
- Modifier les timeouts
- Ajouter des exchanges
- Configurer les symboles prioritaires
- Définir les timeframes supportés

## Sécurité

- Clés API stockées dans `.env` (non committé)
- Support sandbox/testnet pour les tests
- Rate limiting automatique
- Timeouts configurables

## Performance

- Distribution sur plusieurs nœuds Raspberry Pi
- Parallélisation des requêtes
- Pool de connexions réutilisables
- Rate limiting intelligent

## Troubleshooting

### Erreur d'import

Vérifier que l'environnement conda est activé et que les dépendances sont installées.

### Erreur de connexion Dispy

Vérifier que:
- Les nœuds sont accessibles sur le réseau
- Les nœuds ont dispy installé
- Les nœuds ont les workers démarrés

### Rate limiting

Si tu reçois des erreurs de rate limiting:
- Augmenter `RATE_LIMIT_PER_SECOND` dans `.env`
- Réduire la fréquence des requêtes
- Utiliser plusieurs exchanges en parallèle

## Documentation

- `docs/architecture_ccxt.md`: Documentation détaillée de l'architecture
- [CCXT Documentation](https://docs.ccxt.com): Documentation officielle de CCXT
- [Dispy Documentation](http://dispy.sourceforge.net): Documentation de Dispy

## Support

Pour les problèmes ou questions:
1. Vérifier la documentation
2. Vérifier les logs
3. Consulter les exemples dans `exchanges/example_usage.py`

