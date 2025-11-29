# CryptoCluster

Collecte et stockage distribué de données crypto avec CCXT, RedisTimeSeries et InfluxDB.

## Architecture

- **Collecte** : CCXT pour récupérer les données depuis les exchanges
- **Buffer temps réel** : RedisTimeSeries (1-3 jours en RAM)
- **Stockage historique** : InfluxDB (7-15 jours sur disque)
- **Distribution** : Dispy pour distribuer les tâches sur plusieurs Raspberry Pi
- **Métadonnées** : Module crypto_metadata pour collecter les informations sur les cryptos

## Configuration actuelle

- **Nœud de stockage** : `node8.lan` (RedisTimeSeries + InfluxDB)
- **Nœud master** : `node9.lan` (scheduler Dispy)
- **Workers** : `node6.lan` à `node14.lan` (9 workers pour collecte et calculs)
- **Exchanges** : Binance (1 seul pour commencer)
- **Paires** : 
  - Paires USDT : BTC, ETH, BNB, SOL, XRP, ADA, DOT, MATIC, LINK, AVAX, UNI, LTC, ATOM
  - Paires EUR : BTC, ETH, XRP, BNB, SOL, ADA, DOT, MATIC, LINK, AVAX
  - Paires croisées : BTC/ETH, ETH/XRP, BTC/XRP, etc. (pour arbitrage triangulaire)

## Quickstart

```bash
# Windows / PowerShell
conda create -n cryptocluster python=3.9 -y
conda activate cryptocluster
pip install -r requirements.txt

# Déploiement + démarrage rapide
scripts\dispy\manage_dispy.ps1 -Action All
python start_collector.py
```

## Installation

### Dépendances

```bash
pip install -r requirements.txt
```

### Configuration

1. **RedisTimeSeries** : doit être installé et démarré sur `node8.lan`
2. **InfluxDB 1.8** : doit être installé et démarré sur `node8.lan`
3. **Variables d'environnement** : optionnel, voir `config/storage_config.py`

### Fichiers de configuration

- `config/storage_config.py` : Configuration Redis et InfluxDB
- `config/exchanges_config.py` : Configuration des exchanges
- `inventory/nodes.yaml` : Configuration des nœuds du cluster

## Démarrage

### 1. Découvrir les paires disponibles (recommandé)

Avant de lancer la collecte, découvre les paires disponibles sur l'exchange et les cycles d'arbitrage :

```bash
conda activate cryptocluster
python scripts/tools/discover_pairs.py
```

Ce script va :
- Se connecter à Binance
- Lister toutes les paires disponibles
- Filtrer les paires désirées (PRIORITY_SYMBOLS)
- Trouver les cycles d'arbitrage (EUR → BTC → ETH → XRP → EUR, etc.)
- Afficher les paires recommandées pour la collecte

### 2. Lancer le collector

```bash
# Activer l'environnement conda si nécessaire
conda activate cryptocluster

# Lancer le collector (détecte automatiquement les paires disponibles)
python start_collector.py
```

Le collector va automatiquement :
- Détecter les paires disponibles sur l'exchange
- Filtrer les paires désirées
- Trouver les cycles d'arbitrage
- Répartir les paires sur les workers
- Lancer la collecte

Le script lance automatiquement :
- Collecte continue des tickers (toutes les secondes)
- Synchronisation RedisTimeSeries → InfluxDB (toutes les 60 secondes)
- Calcul des bougies
- Calcul des stratégies (RSI)

Appuyez sur `Ctrl+C` pour arrêter proprement.

### Méthodes alternatives

#### Pipeline complet manuel

```python
from exchanges.distributed_collector import DistributedCollector

collector = DistributedCollector()

# Pipeline automatique : collecte → sync → bougies → stratégies
collector.run_full_pipeline(collect_interval=1, sync_interval=60)
```

#### Collecte seule

```python
from exchanges.distributed_collector import DistributedCollector

with DistributedCollector() as collector:
    # Collecte continue
    collector.collect_tickers_continuous(interval_seconds=1)
```

#### Exemples détaillés

Voir `exchanges/example_distributed_usage.py` pour plus d'exemples :

```bash
python exchanges/example_distributed_usage.py pipeline  # Pipeline complet
python exchanges/example_distributed_usage.py collect    # Collecte seule
python exchanges/example_distributed_usage.py sync      # Sync seule
python exchanges/example_distributed_usage.py strategies # Calcul stratégies
```

## Structure du projet

```
CryptoCluster/
├── config/              # Configuration centralisée
│   ├── storage_config.py      # Redis + InfluxDB
│   ├── exchanges_config.py    # Exchanges CCXT
│   └── dispy_config.py        # Dispy
├── exchanges/           # Code des exchanges
│   ├── distributed_collector.py   # Orchestrateur principal
│   ├── dispy_storage_workers.py   # Workers collecte/stockage
│   ├── dispy_strategy_workers.py   # Workers stratégies
│   └── ...
├── inventory/           # Configuration des nœuds
│   ├── nodes.yaml      # Fichier YAML
│   └── nodes.py        # Utilitaires de chargement
└── docs/               # Documentation
```

## Architecture des données

### RedisTimeSeries
- Séries : `tick:{exchange}:{symbol}:price`, `tick:{exchange}:{symbol}:volume`
- Rétention : 3 jours

### InfluxDB
- Measurement `ticks` : ticks individuels
- Measurement `candles` : bougies OHLCV
- Rétention : 15 jours pour ticks, 90 jours pour bougies

## Monitoring

### Vérifier l'état du système

Un script de monitoring permet de voir l'état complet du système :

```bash
conda activate cryptocluster
python scripts/monitoring/monitor_system.py
```

Ce script affiche :
- **État des workers Dispy** : quels nœuds sont actifs, leurs PIDs
- **État de Redis/RedisTimeSeries** : connexion, nombre de séries, dernières valeurs
- **État d'InfluxDB** : connexion, measurements, nombre de points
- **Statut de la collecte** : séries actives, fraîcheur des données

### Scripts de diagnostic

- `scripts/monitoring/check_redis.py` : Vérifie Redis et RedisTimeSeries
- `scripts/monitoring/check_influxdb.py` : Vérifie InfluxDB
- `scripts/monitoring/monitor_system.py` : Vue d'ensemble du système
- `scripts/monitoring/health_check.py` : Health checks rapides (retour de code, pour CI/cron)

## Documentation

### Architecture

- `docs/architecture_ccxt.md` - Intégration CCXT
- `docs/architecture_api.md` - Architecture de l'API FastAPI
- `docs/architecture_web.md` - Architecture de l'interface web Next.js avec ECharts
- `docs/architecture_dispy_stockage_distribue.md` - Architecture distribuée avec Dispy
- `docs/architecture_redis_influx_multi_pi.md` - Architecture multi-Pi avec Redis et InfluxDB
- `docs/ARCHITECTURE_COMPLETE.md` - Vue d'ensemble de l'architecture complète

### Stratégies de Trading

- `docs/strategies/README.md` - Vue d'ensemble des stratégies
- `docs/strategies/mathematical_foundations.md` - Fondements mathématiques
- `docs/strategies/strategy_performance_analysis.md` - Analyse de performance
- `docs/strategies/candlestick_patterns_detailed.md` - Guide complet des patterns de chandelles

### Scripts

Voir `docs/scripts/README.md` pour tous les guides des scripts :
- Service Dispy worker
- Configuration SSH
- Compatibilité Samba + SSH

### Installation

- `docs/installation_redis_timeseries_rpi.md` - Installation RedisTimeSeries sur Raspberry Pi
- `docs/verification_redis_timeseries.md` - Vérification de RedisTimeSeries

### Tests

- **[TESTING.md](TESTING.md)** - Guide complet des tests unitaires et d'intégration
- **[tests/README.md](../tests/README.md)** - Documentation détaillée des tests

### Déploiement

- **[DEPLOYMENT.md](DEPLOYMENT.md)** - Guide complet de déploiement sur le cluster

### Conversations Cursor

Les conversations historiques avec Cursor AI sont archivées dans `docs/cursor_conversations/`.

## Prochaines étapes

Voir `docs/TODO.md` pour la liste complète des tâches à venir.

Principales directions :
1. Interface web pour visualisation en temps réel
2. Système Pub/Sub pour bougies et indicateurs
3. Plus de stratégies de trading avancées
4. Support de plus d'exchanges
