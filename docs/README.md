# CryptoCluster

Collecte et stockage distribué de données crypto avec CCXT, RedisTimeSeries et InfluxDB.

## Architecture

- **Collecte** : CCXT pour récupérer les données depuis les exchanges
- **Buffer temps réel** : RedisTimeSeries (1-3 jours en RAM)
- **Stockage historique** : InfluxDB (7-15 jours sur disque)
- **Distribution** : Dispy pour distribuer les tâches sur plusieurs Raspberry Pi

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

## Guides Scripts

Pour toutes les instructions détaillées sur les scripts (Dispy, SSH, Samba):

- `docs/scripts_dispy_worker.md` - service systemd du worker Dispy
- `docs/scripts_samba_ssh.md` - compatibilité Samba et SSH par clés
- `docs/scripts_ssh_keys.md` - configuration des clés SSH

### Outils Dispy

- `scripts/dispy/manage_dispy.ps1` : Script unifié (Deploy / Restart / UpdatePythonPath)
- `scripts/dispy/deploy_project_code.ps1` : Copier le code sous /opt/cryptocluster et mettre à jour PYTHONPATH
- `scripts/dispy/deploy_dispy_worker.ps1` : Déployer/mettre à jour le worker systemd sur les nœuds
- `scripts/dispy/update_dispy_worker_ips.ps1` : Mettre à jour les IPs dans le service sur chaque nœud
- `scripts/dispy/diagnose_dispy_nodes.ps1` : Diagnostiquer les nœuds qui ne se connectent pas
- `scripts/dispy/dispy_worker.py` : Script Python exécuté sur les nœuds (service)
- `scripts/dispy/dispy_worker.service` : Unité systemd du worker

### Outils SSH

- `scripts/ssh/setup_ssh_keys.ps1` : Configurer l'authentification SSH par clés sur tous les nœuds
- `scripts/ssh/fix_ssh_permissions.ps1` : Corriger les permissions `.ssh` et `authorized_keys`
- `scripts/ssh/replace_ssh_keys.ps1` : Remplacer complètement `authorized_keys` par la clé locale
- `scripts/ssh/fix_home_permissions.ps1` : Remettre `/home/pi` en 755 et réparer les clés
- `scripts/ssh/configure_ssh_for_samba.ps1` : Mettre `StrictModes no` pour compatibilité Samba

## Prochaines étapes

1. Ajouter plus d'exchanges (Coinbase, Kraken, etc.)
2. Ajouter plus de cryptos
3. Configurer les agrégations continues dans InfluxDB
4. Développer plus de stratégies de trading
