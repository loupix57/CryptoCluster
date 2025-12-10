# CryptoCluster

Collecte et stockage distribué de données crypto avec CCXT, RedisTimeSeries et InfluxDB.

## Architecture

- **Collecte** : CCXT pour récupérer les données depuis les exchanges
- **Buffer temps réel** : RedisTimeSeries (1-3 jours en RAM)
- **Stockage historique** : InfluxDB (7-15 jours sur disque)
- **Distribution** : Dispy pour distribuer les tâches sur plusieurs Raspberry Pi
- **Métadonnées** : Module crypto_metadata pour collecter les informations sur les cryptos

## Configuration actuelle

- **Nœud de stockage** : `node6.lan` (RedisTimeSeries + InfluxDB Historique)
- **Nœud InfluxDB** : `node8.lan` (InfluxDB principal)
- **Nœud master** : `node9.lan` (scheduler Dispy)
- **Workers** : `node5.lan` à `node14.lan` (10 workers pour collecte et calculs)
- **Exchanges** : Binance (configurable via `.env`)
- **Paires** : Configurées via `AUTO_PAIR_ASSETS` dans `.env` (par défaut: EUR, BTC, ETH, XRP)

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

1. **RedisTimeSeries** : doit être installé et démarré sur `node6.lan`
2. **InfluxDB 1.8** : doit être installé et démarré sur `node8.lan` (principal) et `node6.lan` (historique)
3. **Variables d'environnement** : copier `env_example.txt` vers `.env` et configurer les clés API

### Fichiers de configuration

- `.env` : Variables d'environnement (clés API, configuration des paires, etc.) - voir `env_example.txt`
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

### 3. Récupération de données historiques

Pour récupérer des données historiques depuis les exchanges et les stocker dans InfluxDB :

```bash
conda activate cryptocluster

# Récupérer les 20 derniers jours pour plusieurs timeframes
python scripts/tools/fetch_historical_data.py --exchange binance --timeframes 1m 5m 1h 6h --days 20

# Récupérer les 2 dernières années
python scripts/tools/fetch_historical_data.py --exchange binance --timeframes 1m 5m 1h 1d --years 2

# Récupérer une période spécifique
python scripts/tools/fetch_historical_data.py --exchange binance --timeframes 1h --start-date 2024-01-01 --end-date 2024-12-31

# Récupérer pour un symbole spécifique
python scripts/tools/fetch_historical_data.py --exchange binance --symbol BTC/EUR --timeframes 1m 5m 1h --days 30

# Voir toutes les options
python scripts/tools/fetch_historical_data.py --help
```

Le script utilise le cluster Dispy pour distribuer la récupération sur tous les workers, optimisant ainsi la vitesse de collecte. Les données sont stockées dans InfluxDB sur `node6.lan` (base `crypto_histo`).

**Options principales :**
- `--exchange` : Exchange à utiliser (ex: binance)
- `--timeframes` : Timeframes à récupérer (ex: 1m 5m 1h 6h 1d)
- `--days`, `--months`, `--years` : Période à récupérer depuis maintenant
- `--start-date`, `--end-date` : Période spécifique (format: YYYY-MM-DD)
- `--symbol` : Symbole spécifique (ex: BTC/EUR)
- `--all-symbols` : Tous les symboles prioritaires
- `--chunk-days` : Taille des chunks pour parallélisation (auto par défaut)
- `--restart-workers` : Redémarrer les workers avant de commencer
- `--clear-db` : Vider la base InfluxDB avant de commencer (ATTENTION: irréversible!)

**Timeframes supportés :** 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, 3d, 1w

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
- `scripts/tools/test_all_dispy_nodes.py` : Test de tous les nœuds Dispy
- `scripts/tools/test_all_pairs.py` : Vérification des paires disponibles sur un exchange
- `scripts/dispy/diagnose_dispy_nodes.ps1` : Diagnostic des nœuds Dispy

## Documentation

### Architecture

- `docs/architecture_ccxt.md` - Intégration CCXT
- `docs/architecture_dispy_stockage_distribue.md` - Architecture distribuée avec Dispy
- `docs/architecture_redis_influx_multi_pi.md` - Architecture multi-Pi avec Redis et InfluxDB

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
