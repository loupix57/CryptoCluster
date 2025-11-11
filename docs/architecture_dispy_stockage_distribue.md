# Architecture Dispy + Stockage distribué (3 nœuds)

## Vue d'ensemble

Combinaison de Dispy pour distribuer les calculs et collecte de données, avec stockage distribué sur 3 nœuds Raspberry Pi (RedisTimeSeries + InfluxDB).

## Architecture globale

```
┌─────────────────────────────────────────────────────────┐
│  Pi 1 (Orchestrateur + Buffer RedisTimeSeries)          │
│  - RedisTimeSeries (buffer temps réel 1-3j)             │
│  - Client Dispy (scheduler)                            │
│  - Coordination multi-Pi                                │
└─────────────────────────────────────────────────────────┘
           ↓          ↓          ↓
    ┌─────────┐ ┌─────────┐ ┌─────────┐
    │ Pi 2    │ │ Pi 3    │ │ Pi 4    │
    │ Worker  │ │ Worker  │ │ Worker  │
    │ + Influx│ │ + Influx│ │ + Influx│
    │ DD 250Go│ │ DD 250Go│ │ DD 250Go│
    └─────────┘ └─────────┘ └─────────┘
```

## Rôles des nœuds

### Pi 1 (Orchestrateur)
- **RedisTimeSeries** : buffer temps réel partagé (accessible depuis tous les Pi)
- **Client Dispy** : scheduler qui distribue les tâches
- **Collecte directe** : peut aussi collecter certaines paires si nécessaire

### Pi 2, 3, 4 (Workers + Stockage)
- **Workers Dispy** : exécutent les tâches distribuées
- **InfluxDB local** : stockage historique sur disque dur USB
- **Collecte distribuée** : chaque Pi peut être assigné à certains exchanges/cryptos

## Le Scheduler Dispy

### Qu'est-ce que le scheduler ?

Le **scheduler** est le composant central de Dispy qui coordonne les jobs entre le client et les workers. C'est le chef d'orchestre qui :

1. Reçoit les jobs soumis par le client
2. Les distribue aux workers disponibles
3. Gère la file d'attente des jobs
4. Collecte les résultats et les renvoie au client

### Architecture Dispy

```
┌─────────────┐
│   Client    │  (ta machine, 192.168.1.238)
│             │  - Soumet les jobs au scheduler
└──────┬──────┘
       │
       ↓
┌─────────────┐
│  Scheduler  │  (coordonne les jobs)
│  Port 9700   │  - Reçoit les jobs du client
└──────┬──────┘  - Les distribue aux workers
       │
       ├──────────┬──────────┬──────────┐
       ↓          ↓          ↓          ↓
┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
│ Worker 1 │ │ Worker 2 │ │ Worker 3 │ │ Worker N │
│ node6    │ │ node7    │ │ node8    │ │ node14   │
│ dispynode│ │ dispynode│ │ dispynode│ │ dispynode│
└──────────┘ └──────────┘ └──────────┘ └──────────┘
```

### Scheduler = Master ou Local ?

Le scheduler peut tourner de deux façons :

#### 1. Scheduler sur le Master (distant)

Le scheduler tourne sur un nœud dédié (ex: node9.lan) :

```
Client (192.168.1.238) → Scheduler (node9.lan:9700) → Workers
```

**Configuration des workers :**
```ini
Environment=DISPY_SCHEDULER_IP=192.168.1.199  # IP de node9.lan
```

**Avantages :**
- Scheduler dédié, plus stable
- Le client peut être éteint sans affecter le scheduler
- Plusieurs clients peuvent utiliser le même scheduler

#### 2. Scheduler Local (sur le client)

Le scheduler tourne sur la même machine que le client :

```
Client (192.168.1.238) = Scheduler (192.168.1.238:9700) → Workers
```

**Configuration des workers :**
```ini
Environment=DISPY_SCHEDULER_IP=192.168.1.238  # IP du client
```

**Avantages :**
- Plus simple à configurer
- Pas besoin d'un nœud dédié
- Le scheduler démarre automatiquement avec `JobCluster`

**Inconvénients :**
- Si le client s'éteint, le scheduler s'arrête aussi
- Un seul client peut utiliser le scheduler à la fois

### Comment ça fonctionne ?

Quand tu crées un `JobCluster` dans ton code Python :

```python
cluster = dispy.JobCluster(
    echo_worker,
    nodes=['node6.lan', 'node7.lan', ...],
    host=LOCAL_IP,  # 192.168.1.238
    reentrant=True
)
```

Dispy démarre automatiquement un **scheduler local** sur ta machine (port 9700 par défaut). Les workers doivent se connecter à ce scheduler pour recevoir les jobs.

### Configuration des Workers

Les workers (dispynode) doivent pointer vers le bon scheduler via la variable d'environnement `DISPY_SCHEDULER_IP` :

```ini
[Service]
Environment=DISPY_LOCAL_IP=192.168.1.214  # IP locale du worker
Environment=DISPY_SCHEDULER_IP=192.168.1.238  # IP du scheduler
```

**Important :** Tous les workers doivent pointer vers le **même scheduler** que le client utilise.

### Problèmes courants

#### 0 workers connectés

**Symptôme :** `Workers connectés: 0/9`

**Causes possibles :**
1. Les workers pointent vers un scheduler différent (ex: node9.lan au lieu de 192.168.1.199)
2. Le firewall bloque les ports 9700-9701
3. Le scheduler n'a pas démarré correctement

**Solution :**
```powershell
# Vérifier la configuration des workers
.\scripts\dispy\check_dispy_connection.ps1

# Mettre à jour l'IP du scheduler sur tous les workers
.\scripts\dispy\fix_scheduler_ip.ps1 -SchedulerHost 192.168.1.238

# Ouvrir le firewall Windows
New-NetFirewallRule -DisplayName "Dispy 9700 TCP" -Direction Inbound -Protocol TCP -LocalPort 9700 -Action Allow
New-NetFirewallRule -DisplayName "Dispy 9701 TCP" -Direction Inbound -Protocol TCP -LocalPort 9701 -Action Allow
```

#### Doublons dans la configuration

**Symptôme :** Plusieurs lignes `Environment=DISPY_SCHEDULER_IP=...` dans le service

**Solution :**
Le script `fix_scheduler_ip.ps1` supprime automatiquement tous les doublons avant d'ajouter une seule ligne propre.

### Ports utilisés

- **Port 9700** : Port du scheduler (communication client ↔ scheduler)
- **Port 9701** : Port des workers (communication scheduler ↔ workers)

Ces ports doivent être ouverts dans le firewall si le scheduler est sur une machine différente des workers.

## Distribution des tâches avec Dispy

### 1. Collecte de données distribuée

Répartition par exchange ou par crypto pour équilibrer la charge.

#### Répartition par exchange

```
Pi 2 → Binance + Coinbase
Pi 3 → Kraken + Gate
Pi 4 → Autres exchanges
```

#### Répartition par crypto (selon volume)

```
Pi 2 → BTC, ETH (gros volumes, beaucoup de ticks)
Pi 3 → ALT coins populaires (SOL, ADA, DOT, etc.)
Pi 4 → ALT coins moins populaires
```

### 2. Calculs de stratégies distribués

Les calculs lourds (indicateurs techniques, backtests, etc.) sont distribués sur les workers.

Exemples de stratégies distribuables :
- Calcul d'indicateurs techniques (RSI, MACD, Bollinger, etc.)
- Backtests sur historique
- Calcul de signaux d'achat/vente
- Analyse de corrélations entre cryptos
- Détection de patterns (triangles, flags, etc.)

## Flux de données complet

```
1. [CCXT Collecte] → Dispy distribue sur workers
                      ↓
2. [Worker Pi X] → Collecte ticker/trades depuis exchange
                      ↓
3. [RedisTimeSeries] → Stockage immédiat (Pi 1, buffer)
                      ↓
4. [Batch sync] → Dispy distribue sync vers InfluxDB
                      ↓
5. [Worker Pi X] → Écriture batch dans InfluxDB local
                      ↓
6. [Agrégations] → Dispy distribue calcul de bougies
                      ↓
7. [Worker Pi X] → Calcul et stockage bougies 1s/1m/5m
                      ↓
8. [Stratégies] → Dispy distribue calculs de stratégies
                      ↓
9. [Worker Pi X] → Calcul indicateurs + signaux
```

## Workers Dispy

### Workers de collecte

#### collect_ticker_worker
Collecte un ticker depuis un exchange et le stocke dans RedisTimeSeries.

```python
def collect_ticker_worker(exchange_id, symbol, config, redis_host):
    """
    Collecte un ticker et le stocke dans RedisTimeSeries.
    
    Args:
        exchange_id: Identifiant de l'exchange
        symbol: Symbole (ex: 'BTC/USDT')
        config: Configuration CCXT
        redis_host: IP du Pi 1 (RedisTimeSeries)
    
    Returns:
        {'success': True, 'timestamp': ..., 'data': ...}
    """
```

#### collect_trades_worker
Collecte les trades récents (streaming).

```python
def collect_trades_worker(exchange_id, symbol, limit, config, redis_host):
    """
    Collecte les trades récents et les stocke dans RedisTimeSeries.
    """
```

### Workers de synchronisation

#### sync_redis_to_influx_worker
Synchronise les données de RedisTimeSeries vers InfluxDB local.

```python
def sync_redis_to_influx_worker(exchange_id, symbol, start_time, end_time, 
                                redis_host, influx_config):
    """
    Récupère les ticks depuis RedisTimeSeries distant et les écrit
    dans InfluxDB local (sur le même Pi que le worker).
    
    Args:
        exchange_id, symbol: Identifiants
        start_time, end_time: Fenêtre de temps
        redis_host: IP du Pi 1 (RedisTimeSeries)
        influx_config: Config InfluxDB locale (host='localhost')
    
    Returns:
        {'success': True, 'points_written': 1234}
    """
```

### Workers de calcul de bougies

#### calculate_candles_worker
Calcule les bougies depuis RedisTimeSeries et les stocke dans InfluxDB.

```python
def calculate_candles_worker(exchange_id, symbol, timeframe, 
                             redis_host, influx_config):
    """
    Calcule les bougies OHLCV depuis RedisTimeSeries et les stocke
    dans InfluxDB local.
    
    Args:
        timeframe: '1s', '1m', '5m', '1h', etc.
        redis_host: IP du Pi 1 (RedisTimeSeries)
        influx_config: Config InfluxDB locale
    
    Returns:
        {'success': True, 'candles_created': 60}
    """
```

### Workers de stratégies

#### calculate_indicator_worker
Calcule un indicateur technique (RSI, MACD, etc.) depuis InfluxDB.

```python
def calculate_indicator_worker(exchange_id, symbol, indicator_type, 
                               timeframe, lookback, influx_config):
    """
    Calcule un indicateur technique depuis les données InfluxDB locales.
    
    Args:
        indicator_type: 'RSI', 'MACD', 'BB', 'SMA', etc.
        timeframe: Timeframe des bougies à utiliser
        lookback: Nombre de périodes à utiliser
        influx_config: Config InfluxDB locale
    
    Returns:
        {'success': True, 'indicator': {...}, 'signal': 'BUY'/'SELL'/'HOLD'}
    """
```

#### backtest_strategy_worker
Exécute un backtest sur historique local.

```python
def backtest_strategy_worker(strategy_name, exchange_id, symbol, 
                             start_date, end_date, influx_config):
    """
    Exécute un backtest de stratégie sur les données historiques locales.
    
    Args:
        strategy_name: Nom de la stratégie ('MA_crossover', 'RSI_oversold', etc.)
        influx_config: Config InfluxDB locale
    
    Returns:
        {'success': True, 'pnl': 1234.56, 'sharpe': 1.23, ...}
    """
```

## Répartition des exchanges et cryptos

### Exemple de configuration

```python
# Répartition par exchange
EXCHANGE_ASSIGNMENTS = {
    'Pi 2': {
        'exchanges': ['binance', 'coinbase'],
        'symbols': ['BTC/USDT', 'ETH/USDT', 'BNB/USDT', ...]
    },
    'Pi 3': {
        'exchanges': ['kraken', 'gate'],
        'symbols': ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', ...]
    },
    'Pi 4': {
        'exchanges': ['huobi', 'mexc', 'bingx'],
        'symbols': ['BTC/USDT', 'ETH/USDT', ...]
    }
}

# Ou répartition par crypto (selon volume)
CRYPTO_ASSIGNMENTS = {
    'Pi 2': {
        'symbols': ['BTC/USDT', 'ETH/USDT'],  # Gros volumes
        'exchanges': ['binance', 'coinbase', 'kraken']
    },
    'Pi 3': {
        'symbols': ['SOL/USDT', 'ADA/USDT', 'DOT/USDT'],  # ALT populaires
        'exchanges': ['binance', 'coinbase', 'kraken']
    },
    'Pi 4': {
        'symbols': ['MATIC/USDT', 'AVAX/USDT', ...],  # ALT moins populaires
        'exchanges': ['binance', 'coinbase', 'kraken']
    }
}
```

## Avantages de cette architecture

### Scalabilité
- Ajouter des Pi = plus de workers = plus de capacité
- Chaque Pi gère son propre InfluxDB (pas de bottleneck central)

### Performance
- Collecte distribuée : parallélisme sur plusieurs exchanges
- Calculs distribués : stratégies calculées en parallèle
- Stockage distribué : IO répartie sur plusieurs disques

### Résilience
- Si un Pi tombe, les autres continuent
- Données réparties : pas de single point of failure
- RedisTimeSeries centralisé reste accessible même si un worker tombe

### Économique
- Utilise plusieurs Pi 3B+ plutôt qu'un serveur puissant
- Échelonnable progressivement (commence avec 1 Pi, ajoute au besoin)

## Limitations et considérations

### Réseau
- Latence entre Pi 1 (Redis) et Pi 2/3/4 (workers)
- Prévoir réseau filaire (Ethernet) pour stabilité
- Vérifier bande passante (USB 2 = ~35 Mo/s)

### Synchronisation
- Délai batch entre Redis et InfluxDB (5-10s)
- Risque de perte si crash avant flush
- Solution : checkpointing + flush fréquent

### Répartition de charge
- Équilibrer les assignations (certaines paires sont plus lourdes)
- Monitorer les charges CPU/IO de chaque Pi
- Ajuster dynamiquement selon performances

## Exemple de code d'orchestration

### Collecte distribuée

```python
from exchanges.dispy_client import DispyExchangeClient
import time

client = DispyExchangeClient(cluster_nodes=['192.168.1.11', '192.168.1.12', '192.168.1.13'])
client.start()

# Configuration de répartition
assignments = {
    '192.168.1.11': {
        'exchanges': ['binance', 'coinbase'],
        'symbols': ['BTC/USDT', 'ETH/USDT', 'BNB/USDT']
    },
    '192.168.1.12': {
        'exchanges': ['kraken', 'gate'],
        'symbols': ['BTC/USDT', 'ETH/USDT', 'SOL/USDT']
    },
    '192.168.1.13': {
        'exchanges': ['huobi', 'mexc'],
        'symbols': ['BTC/USDT', 'ETH/USDT']
    }
}

# Collecte en continu
while True:
    jobs = []
    
    # Créer un job par paire exchange/symbol
    for node_ip, assignment in assignments.items():
        for exchange_id in assignment['exchanges']:
            for symbol in assignment['symbols']:
                job = client._submit_job(
                    collect_ticker_worker,
                    exchange_id,
                    symbol,
                    get_exchange_config(exchange_id),
                    '192.168.1.10'  # IP Pi 1 (RedisTimeSeries)
                )
                jobs.append((job, exchange_id, symbol))
    
    # Attendre les résultats (timeout)
    for job, exchange_id, symbol in jobs:
        try:
            result = job(timeout=5)
            if result['success']:
                print(f"✓ {exchange_id}/{symbol}: {result['data']['last']}")
        except Exception as e:
            print(f"✗ {exchange_id}/{symbol}: {e}")
    
    time.sleep(1)  # Collecte toutes les secondes
```

### Synchronisation distribuée

```python
def sync_all_to_influx(client, redis_host='192.168.1.10'):
    """Synchronise toutes les paires depuis Redis vers InfluxDB local."""
    
    # Récupérer toutes les séries actives depuis Redis
    active_series = get_active_series_from_redis(redis_host)
    
    jobs = []
    for series_key in active_series:
        exchange_id, symbol = parse_series_key(series_key)
        
        # Assigner à un worker spécifique selon la répartition
        worker_node = get_assigned_node(exchange_id, symbol)
        
        # Créer le job de sync
        job = client._submit_job(
            sync_redis_to_influx_worker,
            exchange_id,
            symbol,
            time.time() * 1000 - 60000,  # Dernière minute
            time.time() * 1000,
            redis_host,
            {'host': 'localhost', 'port': 8086, 'database': 'crypto'}
        )
        jobs.append((job, exchange_id, symbol))
    
    # Attendre les résultats
    results = []
    for job, exchange_id, symbol in jobs:
        try:
            result = job(timeout=30)
            results.append(result)
        except Exception as e:
            print(f"Erreur sync {exchange_id}/{symbol}: {e}")
    
    return results
```

### Calcul de stratégies distribué

```python
def calculate_strategies_for_all_symbols(client):
    """Calcule les stratégies pour toutes les paires en parallèle."""
    
    symbols = ['BTC/USDT', 'ETH/USDT', 'SOL/USDT', ...]
    strategies = ['RSI', 'MACD', 'BB']  # Indicateurs à calculer
    
    jobs = []
    for symbol in symbols:
        for strategy in strategies:
            # Assigner à un worker
            worker_node = get_assigned_node_by_symbol(symbol)
            
            # Créer le job
            job = client._submit_job(
                calculate_indicator_worker,
                'binance',  # ou récupérer depuis config
                symbol,
                strategy,
                '1m',  # Timeframe
                14,  # Lookback
                {'host': 'localhost', 'port': 8086, 'database': 'crypto'}
            )
            jobs.append((job, symbol, strategy))
    
    # Collecter les résultats
    signals = {}
    for job, symbol, strategy in jobs:
        try:
            result = job(timeout=60)
            if result['success']:
                if symbol not in signals:
                    signals[symbol] = {}
                signals[symbol][strategy] = result['signal']
        except Exception as e:
            print(f"Erreur calcul {strategy} pour {symbol}: {e}")
    
    return signals
```

## Fichiers créés

### Workers Dispy

1. **`exchanges/dispy_storage_workers.py`** :
   - `collect_ticker_worker` : Collecte tickers depuis CCXT → RedisTimeSeries
   - `collect_trades_worker` : Collecte trades → RedisTimeSeries
   - `sync_redis_to_influx_worker` : Sync RedisTimeSeries → InfluxDB local
   - `calculate_candles_worker` : Calcule bougies depuis Redis → InfluxDB local

2. **`exchanges/dispy_strategy_workers.py`** :
   - `calculate_indicator_worker` : Calcule indicateurs techniques (RSI, MACD, BB, etc.)
   - `backtest_strategy_worker` : Exécute backtests sur historique local

### Orchestrateur

3. **`exchanges/distributed_collector.py`** :
   - Classe `DistributedCollector` qui orchestre toutes les tâches
   - Méthodes :
     - `collect_tickers_continuous()` : Collecte continue
     - `sync_to_influxdb()` : Synchronisation périodique
     - `calculate_candles_distributed()` : Calcul de bougies
     - `calculate_strategies_distributed()` : Calcul de stratégies
     - `run_full_pipeline()` : Pipeline complet automatique

### Exemple d'utilisation

4. **`exchanges/example_distributed_usage.py`** :
   - Exemples concrets d'utilisation
   - Pipeline complet de bout en bout

## Utilisation rapide

```python
from exchanges.distributed_collector import DistributedCollector

# Configurer les nœuds
CLUSTER_NODES = ['192.168.1.11', '192.168.1.12', '192.168.1.13']
REDIS_HOST = '192.168.1.10'  # Pi 1 avec RedisTimeSeries

# Créer l'orchestrateur
collector = DistributedCollector(
    cluster_nodes=CLUSTER_NODES,
    redis_host=REDIS_HOST
)

# Démarrer
collector.start()

# Option 1 : Collecte continue
collector.collect_tickers_continuous(interval_seconds=1)

# Option 2 : Pipeline complet (recommandé)
collector.run_full_pipeline(collect_interval=1, sync_interval=60)

# Option 3 : Tâches individuelles
collector.sync_to_influxdb(lookback_minutes=5)
collector.calculate_candles_distributed(timeframe='1m')
signals = collector.calculate_strategies_distributed(indicator_type='RSI')
```

## Installation requise

Voir `requirements.txt` pour toutes les dépendances. Principales :
- `dispy` : Distribution de calcul
- `redis` + `redistimeseries` : Buffer temps réel
- `influxdb` : Stockage historique
- `pandas` + `numpy` : Calculs de stratégies

## Configuration réseau

**Important** : Avant de lancer, vérifier :
1. **RedisTimeSeries** doit être accessible depuis tous les workers (Pi 1, IP fixe recommandée)
2. **InfluxDB** doit être installé localement sur chaque worker (Pi 2, 3, 4)
3. **Réseau filaire** recommandé pour stabilité (Ethernet plutôt que WiFi)
4. **Firewall** : ouvrir les ports Dispy (51347, 51348 par défaut)

## Prochaines étapes

1. ✅ **Workers Dispy créés** pour collecte, sync, et stratégies
2. ✅ **Orchestrateur créé** qui distribue les tâches
3. ⏳ **Configurer la répartition** des exchanges/cryptos selon tes besoins
4. ⏳ **Installer InfluxDB** sur chaque worker (Pi 2, 3, 4)
5. ⏳ **Tester avec quelques paires** avant de scaler
6. ⏳ **Monitorer les performances** et ajuster la répartition si besoin

