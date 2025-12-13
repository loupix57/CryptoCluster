# CryptoCluster

Toute la documentation détaillée est maintenant dans `docs/`.

Consulte en priorité:
- `docs/README.md` - vue d'ensemble, installation, démarrage, scripts utiles
- `docs/verification_redis_timeseries.md` - vérification RedisTimeSeries via redis-cli

## Configuration actuelle

- **Nœud de stockage** : `node6.lan` (RedisTimeSeries)
- **Nœud InfluxDB Historique** : `node8.lan` (InfluxDB pour données historiques et indicateurs)
- **Nœud master** : `node9.lan` (scheduler Dispy)
- **Nœud ML/IA** : Configuré dans `inventory/nodes.yaml` comme `ml_node` (inference des modèles ML en temps réel)
- **Workers** : `node5.lan` à `node14.lan` (10 workers pour collecte et calculs)
- **Exchanges** : Binance (configurable via `.env`)
- **Paires** : Configurées via `AUTO_PAIR_ASSETS` dans `.env` (par défaut: EUR, BTC, ETH, XRP)

## Installation rapide

```bash
# Windows / PowerShell
conda create -n cryptocluster python=3.9 -y
conda activate cryptocluster
pip install -r requirements.txt
```

### Configuration

1. **RedisTimeSeries** : doit être installé et démarré sur `node6.lan`
2. **InfluxDB 1.8** : doit être installé et démarré sur `node8.lan` (historique et indicateurs)
3. **Variables d'environnement** : copier `env_example.txt` vers `.env` et configurer les clés API

### Fichiers de configuration

- `.env` : Variables d'environnement (clés API, configuration des paires, etc.) - voir `env_example.txt`
- `config/storage_config.py` : Configuration Redis et InfluxDB
- `config/exchanges_config.py` : Configuration des exchanges
- `inventory/nodes.yaml` : Configuration des nœuds du cluster

## Déploiement et démarrage

### 1. Découvrir les paires disponibles (recommandé)

Avant de lancer la collecte, découvre les paires disponibles sur l'exchange et les cycles d'arbitrage :

```bash
conda activate cryptocluster
python scripts/tools/discover_pairs.py
```

Ce script va :
- Se connecter à Binance
- Lister toutes les paires disponibles
- Filtrer les paires désirées (PRIORITY_SYMBOLS ou AUTO_PAIR_ASSETS depuis `.env`)
- Trouver les cycles d'arbitrage (EUR → BTC → ETH → XRP → EUR, etc.)
- Afficher les paires recommandées pour la collecte

### 2. Lancer le collector

```bash
# 1) Déployer le code sur les nœuds et redémarrer les workers
conda activate cryptocluster
scripts\dispy\manage_dispy.ps1 -Action All

# 2) Lancer le collector (détecte automatiquement les paires disponibles)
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

### Récupération de données historiques

Pour récupérer des données historiques depuis les exchanges :

```bash
conda activate cryptocluster

# Récupérer les 20 derniers jours pour plusieurs timeframes
python scripts/tools/fetch_historical_data.py --exchange binance --timeframes 1m 5m 1h 6h --days 20

# Récupérer les 2 dernières années
python scripts/tools/fetch_historical_data.py --exchange binance --timeframes 1m 5m 1h 1d --years 2

# Récupérer une période spécifique
python scripts/tools/fetch_historical_data.py --exchange binance --timeframes 1h --start-date 2024-01-01 --end-date 2024-12-31

# Voir toutes les options
python scripts/tools/fetch_historical_data.py --help
```

Le script utilise le cluster Dispy pour distribuer la récupération sur tous les workers, optimisant ainsi la vitesse de collecte.

### Calcul des indicateurs et features pour l'IA

Pour calculer les indicateurs techniques, patterns de chandeliers et labels depuis les données historiques :

```bash
conda activate cryptocluster

# Calculer pour 2 mois de données
python scripts/tools/compute_indicators.py --exchange binance --months 2

# Calculer pour 2 ans
python scripts/tools/compute_indicators.py --exchange binance --years 2

# Calculer pour des paires spécifiques
python scripts/tools/compute_indicators.py --exchange binance --symbols BTC/EUR ETH/EUR --months 1

# Supprimer les indicateurs existants avant de recalculer
python scripts/tools/compute_indicators.py --exchange binance --months 2 --clear-db

# Voir toutes les options
python scripts/tools/compute_indicators.py --help
```

Les indicateurs sont stockés dans InfluxDB (base `crypto_histo` sur `node8.lan`), organisés en 9 measurements séparées par famille :
- `indicators_trend` : Moyennes mobiles, VWAP, pivots
- `indicators_momentum` : RSI, MACD, ADX, etc.
- `indicators_volatility` : Bollinger Bands, ATR, Donchian
- `indicators_volume` : OBV, Volume MA
- `patterns_candlestick` : Tous les patterns de chandeliers
- `features_price_action` : Range, body, shadows
- `features_temporal` : Features temporelles (hour, day, month, encodages cycliques)
- `features_derived` : Croisements, ratios dérivés
- `labels` : Labels pour l'entraînement ML (retours futurs, classes)

Voir `docs/indicators_storage_guide.md` pour plus de détails.

### Entraînement et inference ML

L'entraînement et l'inference se font directement sur le nœud ML (configuré dans `inventory/nodes.yaml`) pour profiter des bibliothèques optimisées :

```powershell
# 1. Déployer le code d'entraînement (utilise ml_node depuis nodes.yaml)
.\scripts\ml\deploy_training.ps1

# 2. Entraîner les modèles sur le nœud ML (via SSH)
# Le nœud ML est configuré dans inventory/nodes.yaml (ml_node)
ssh pi@<ml_node> "cd /opt/cryptocluster && python3 scripts/ml/train_models.py --exchange binance --symbols BTC/EUR ETH/EUR --timeframes 1m 5m --years 2"

# 3. Déployer le système d'inference (si pas déjà fait)
.\scripts\ml\deploy_inference.ps1

# 4. Démarrer le service d'inference
ssh pi@<ml_node> "sudo systemctl start ml_inference.service"
```

Les modèles sont entraînés et stockés sur le nœud ML, qui fait aussi l'inference en temps réel depuis RedisTimeSeries.

Voir `docs/ml_trading_pipeline.md` et `docs/ml_node_setup.md` pour plus de détails.

### Tests et vérifications

```bash
conda activate cryptocluster
# Vérifier tous les nœuds Dispy
python scripts/tools/test_all_dispy_nodes.py
# Vérifier les paires disponibles sur un exchange
python scripts/tools/test_all_pairs.py
```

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
├── crypto_metadata/     # Module de collecte de métadonnées crypto
│   ├── core/            # Interfaces et services
│   ├── providers/       # Providers de données (CoinGecko, Etherscan, etc.)
│   ├── repository/      # Gestion du stockage
│   └── examples/        # Exemples d'utilisation
├── api/                 # API FastAPI
│   ├── routers/         # Endpoints API
│   ├── services/        # Services (Redis, InfluxDB)
│   └── models/          # Modèles de données
├── ai/                  # Module d'intelligence artificielle
│   ├── ml/              # Machine Learning
│   ├── nlp/             # Natural Language Processing
│   └── anomaly/         # Détection d'anomalies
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

**Base `crypto_histo` (sur `node8.lan`)** :

- **Measurement `candles`** : bougies OHLCV historiques
- **Measurements d'indicateurs** (9 measurements séparées) :
  - `indicators_trend` : Moyennes mobiles, VWAP, pivots
  - `indicators_momentum` : RSI, MACD, ADX, CCI, Williams %R, Momentum
  - `indicators_volatility` : Bollinger Bands, ATR, Donchian
  - `indicators_volume` : OBV, Volume MA
  - `patterns_candlestick` : Patterns de chandeliers
  - `features_price_action` : Range, body, shadows
  - `features_temporal` : Features temporelles (hour, day, month, encodages cycliques)
  - `features_derived` : Croisements, ratios dérivés
  - `labels` : Labels pour l'entraînement ML

Toutes les measurements partagent les tags : `exchange`, `symbol`, `timeframe`

Voir `docs/indicators_storage_guide.md` pour plus de détails sur les indicateurs.

Raccourcis utiles:

```bash
conda activate cryptocluster
python scripts/monitoring/monitor_system.py
python scripts/monitoring/health_check.py
```

### Scripts de diagnostic

- `scripts/monitoring/check_redis.py` : Vérifie Redis et RedisTimeSeries
- `scripts/monitoring/check_influxdb.py` : Vérifie InfluxDB
- `scripts/dispy/diagnose_dispy_nodes.ps1` : Diagnostic des nœuds Dispy
- `scripts/monitoring/monitor_system.py` : Vue d'ensemble du système
- `scripts/monitoring/health_check.py` : Health checks rapides (retour de code, pour CI/cron)
- `scripts/tools/test_all_dispy_nodes.py` : Test de tous les nœuds Dispy
- `scripts/tools/test_all_pairs.py` : Vérification des paires disponibles sur un exchange

### Outils Dispy

- `scripts/dispy/manage_dispy.ps1` : Script unifié pour déployer et gérer le cluster Dispy
  - `-Action All` : Déploie le code, met à jour les workers et redémarre tout
  - `-Action Deploy` : Déploie uniquement le code
  - `-Action Restart` : Redémarre uniquement les workers
- `scripts/dispy/deploy_project_code.ps1` : Copier le code sous /opt/cryptocluster et mettre à jour PYTHONPATH
- `scripts/dispy/deploy_dispy_worker.ps1` : Déployer/mettre à jour le worker systemd sur les nœuds
- `scripts/dispy/diagnose_dispy_nodes.ps1` : Diagnostiquer les nœuds qui ne se connectent pas
- `scripts/dispy/dispy_worker.py` : Script Python exécuté sur les nœuds (service)
- `scripts/dispy/dispy_worker.service` : Unité systemd du worker

### Outils SSH

- `scripts/ssh/setup_ssh_keys.ps1` : Configurer l'authentification SSH par clés sur tous les nœuds
- `scripts/ssh/fix_ssh_permissions.ps1` : Corriger les permissions `.ssh` et `authorized_keys`
- `scripts/ssh/replace_ssh_keys.ps1` : Remplacer complètement `authorized_keys` par la clé locale
- `scripts/ssh/fix_home_permissions.ps1` : Remettre `/home/pi` en 755 et réparer les clés
- `scripts/ssh/configure_ssh_for_samba.ps1` : Mettre `StrictModes no` pour compatibilité Samba

## Rappels utiles

- Windows 10 / PowerShell: évite les pipes ou chaînages `|` et `&&`. Exécute les commandes une par une.
- Toujours activer l'environnement conda `cryptocluster` avant de lancer les scripts Python.
- Si un nœud est hors-ligne (ex: `node10.lan`), laisse-le de côté, le cluster fonctionne avec les autres.

## Modules disponibles

### Module Crypto Metadata

Collecte de métadonnées sur les cryptomonnaies :
- Market cap, prix, volume (CoinGecko)
- Contrats blockchain Solidity (Etherscan)
- Détection des liens entre cryptos (wrapped tokens, forks, bridges)
- Brevets et propriété intellectuelle

Voir `crypto_metadata/README.md` pour plus de détails.

### Module API

API REST et WebSocket pour exposer les données de trading.

Voir `api/README.md` pour plus de détails.

### Module AI

Intelligence artificielle pour l'analyse des données crypto.

Voir `ai/README.md` pour plus de détails.

## Prochaines étapes

1. Ajouter plus d'exchanges (Coinbase, Kraken, etc.)
2. Ajouter plus de cryptos
3. Configurer les agrégations continues dans InfluxDB
4. Développer plus de stratégies de trading
5. Intégrer les métadonnées crypto dans l'API

