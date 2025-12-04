# Architecture RedisTimeSeries + InfluxDB multi-Pi

## Vue d'ensemble

Architecture distribuée pour collecter des données crypto depuis plusieurs exchanges (CCXT) avec stockage hybride RedisTimeSeries + InfluxDB sur plusieurs Raspberry Pi.

## Principe de base

### Flux de données

```
[Exchange via CCXT] 
    ↓
[RedisTimeSeries] → Buffer temps réel (1-3 jours en RAM)
    ↓ (batch toutes les 5-10s)
[InfluxDB] → Historique (7-15 jours sur disque)
```

### Rôle de chaque composant

- **RedisTimeSeries** : 
  - Buffer ultra-rapide en RAM
  - Requêtes temps réel (dernier prix, variations récentes)
  - Rétention courte (1-3 jours max)
  - Pub/Sub pour notifications temps réel

- **InfluxDB** :
  - Stockage historique sur disque dur
  - Agrégations continues (bougies 1s, 1m, 5m)
  - Rétention configurable (7-15 jours selon espace disque)
  - Requêtes analytiques sur l'historique

## Estimation des volumes

### Exemple concret

Supposons :
- **3 exchanges** : Binance, Coinbase, Kraken
- **10 cryptos** : BTC, ETH, BNB, ADA, SOL, MATIC, DOT, AVAX, LINK, UNI
- **Total paires** : 30 (chaque crypto sur chaque exchange)

Volume par paire :
- **BTC/USDT** sur Binance : ~200-500 ticks/s (très liquide)
- **ETH/USDT** sur Binance : ~100-300 ticks/s
- **ALT coins** : ~5-50 ticks/s selon liquidité
- **Paires moins liquides** : ~1-10 ticks/s

**Total estimé** : 1000-3000 ticks/s selon moment du jour et liquidité.

### Calcul de stockage

Avec **2k ticks/s** au total et **50 octets/point** (compression) :
- Par jour : 2 000 × 86 400 × 50 = **~8,6 Go/jour**
- 7 jours : ~60 Go
- 15 jours : ~130 Go

**→ 250 Go suffit largement pour 15 jours**

## Architecture multi-Pi

### Option 1 : Répartition par exchange

```
┌─────────────────────────────────────┐
│  Pi 1 (Orchestrateur + Buffer)     │
│  - RedisTimeSeries (buffer 1-3j)   │
│  - Collecte CCXT (répartition)     │
│  - Coordination multi-Pi            │
└─────────────────────────────────────┘
           ↓        ↓        ↓
    ┌─────────┐ ┌─────────┐ ┌─────────┐
    │ Pi 2    │ │ Pi 3    │ │ Pi 4    │
    │ Binance │ │ Coinbase│ │ Kraken  │
    │ + DD    │ │ + DD    │ │ + DD    │
    │ InfluxDB│ │ InfluxDB│ │ InfluxDB│
    └─────────┘ └─────────┘ └─────────┘
```

### Option 2 : Répartition par crypto (selon volume)

```
┌─────────────────────────────────────┐
│  Pi 1 (Orchestrateur + Buffer)     │
│  - RedisTimeSeries                  │
│  - Toutes les cryptos              │
└─────────────────────────────────────┘
           ↓        ↓
    ┌─────────┐ ┌─────────┐
    │ Pi 2    │ │ Pi 3    │
    │ BTC/ETH │ │ ALT     │
    │ + DD    │ │ + DD    │
    │ InfluxDB│ │ InfluxDB│
    └─────────┘ └─────────┘
```

### Option 3 : Architecture simple (1 Pi pour tout)

```
┌─────────────────────────────────────┐
│  Pi 1                               │
│  - RedisTimeSeries (RAM, 1-3j)      │
│  - InfluxDB (DD USB 250Go, 7-15j)  │
│  - CCXT collecte                    │
└─────────────────────────────────────┘
```

## Schémas de données

### RedisTimeSeries

Structure des séries :
- `tick:{exchange}:{symbol}:price` → Prix
- `tick:{exchange}:{symbol}:volume` → Volume
- `candle:{exchange}:{symbol}:{interval}:open` → Bougie open
- `candle:{exchange}:{symbol}:{interval}:high` → Bougie high
- etc.

Exemple :
```
tick:binance:BTC/USDT:price
tick:binance:BTC/USDT:volume
tick:coinbase:BTC/USDT:price
```

### InfluxDB

**Measurement** : `ticks`
**Tags** : `exchange`, `symbol`
**Fields** : `price`, `volume`
**Time** : timestamp (nanosecondes)

**Measurement** : `candles`
**Tags** : `exchange`, `symbol`, `timeframe`
**Fields** : `open`, `high`, `low`, `close`, `volume`
**Time** : début de la bougie

## Flux de synchronisation

### Processus de collecte

1. **CCXT collecte** les ticks depuis les exchanges
2. **Stockage immédiat** dans RedisTimeSeries (ultra-rapide)
3. **Batch toutes les 5-10 secondes** → écriture dans InfluxDB
4. **Agrégation continue** dans InfluxDB pour créer les bougies
5. **Retention automatique** : Redis purge > 3 jours, InfluxDB purge > 15 jours

### Code Python exemple

```python
import redis
from redis import Redis
import redis_timeseries as rts
from influxdb import InfluxDBClient
import ccxt
import time
from collections import defaultdict

# Connexions
r = redis.Redis(host='localhost', port=6379, decode_responses=True)
rts_client = rts.Client(r)
influx = InfluxDBClient(host='localhost', port=8086, database='crypto')

# Buffer pour batch InfluxDB
buffer_influx = []

def collecter_et_stocker(exchange_id, symbol):
    """Collecte depuis CCXT et stocke dans Redis + buffer InfluxDB"""
    exchange = getattr(ccxt, exchange_id)()
    exchange.load_markets()
    
    ticker = exchange.fetch_ticker(symbol)
    timestamp_ms = int(time.time() * 1000)
    
    # RedisTimeSeries (immédiat)
    series_price = f"tick:{exchange_id}:{symbol}:price"
    series_volume = f"tick:{exchange_id}:{symbol}:volume"
    
    rts_client.add(series_price, timestamp_ms, ticker['last'])
    rts_client.add(series_volume, timestamp_ms, ticker['baseVolume'])
    
    # Buffer InfluxDB (batch)
    buffer_influx.append({
        "measurement": "ticks",
        "tags": {
            "exchange": exchange_id,
            "symbol": symbol
        },
        "fields": {
            "price": ticker['last'],
            "volume": ticker['baseVolume']
        },
        "time": timestamp_ms * 1000000  # nanosecondes
    })
    
    # Flush batch toutes les 5 secondes ou 100 points
    if len(buffer_influx) >= 100:
        influx.write_points(buffer_influx)
        buffer_influx.clear()

def synchroniser_bougies(exchange_id, symbol, interval_secondes=60):
    """Calcule les bougies depuis Redis et les stocke dans InfluxDB"""
    end_time = int(time.time() * 1000)
    start_time = end_time - (interval_secondes * 1000)
    
    # Récupérer ticks depuis RedisTimeSeries
    series_price = f"tick:{exchange_id}:{symbol}:price"
    ticks = rts_client.range(series_price, start_time, end_time)
    
    if not ticks:
        return
    
    prices = [price for _, price in ticks]
    
    # Calculer OHLCV
    candle_data = {
        "measurement": "candles",
        "tags": {
            "exchange": exchange_id,
            "symbol": symbol,
            "timeframe": f"{interval_secondes}s"
        },
        "fields": {
            "open": prices[0],
            "high": max(prices),
            "low": min(prices),
            "close": prices[-1],
            "volume": sum([vol for _, vol in ticks])  # simplifié
        },
        "time": start_time * 1000000
    }
    
    influx.write_points([candle_data])
```

## Configuration multi-Pi

### Pi 1 (Orchestrateur)

```python
# orchestrateur.py
import redis
from exchanges.exchange_manager import ExchangeManager

# Redis partagé (accessible depuis tous les Pi)
r = redis.Redis(host='192.168.1.10', port=6379)  # IP Pi 1

# Collecte depuis plusieurs exchanges
exchanges = ['binance', 'coinbase', 'kraken']
symbols = ['BTC/USDT', 'ETH/USDT', ...]

manager = ExchangeManager()

for exchange_id in exchanges:
    exchange = manager.get_exchange(exchange_id)
    for symbol in symbols:
        # Collecte et stocke dans RedisTimeSeries
        ticker = exchange.fetch_ticker(symbol)
        # ... stockage RedisTimeSeries
```

### Pi 2, 3, 4 (Workers InfluxDB)

Chaque Pi gère un subset d'exchanges ou cryptos :

```python
# worker_influx.py sur Pi 2
import redis
from influxdb import InfluxDBClient
import time

# Redis distant (Pi 1)
r_remote = redis.Redis(host='192.168.1.10', port=6379)

# InfluxDB local (Pi 2)
influx_local = InfluxDBClient(host='localhost', port=8086, database='crypto')

# Synchroniser depuis Redis vers InfluxDB local
def sync_redis_to_influx(exchange_id, symbol):
    # Récupérer ticks récents depuis RedisTimeSeries distant
    # Écrire batch dans InfluxDB local
    pass
```

## Avantages de cette architecture

### RedisTimeSeries seul
- ✅ Ultra-rapide pour temps réel
- ❌ Limité par la RAM (1-3 jours max)
- ❌ Pas de requêtes analytiques complexes

### InfluxDB seul
- ✅ Bon stockage historique
- ❌ Plus lent pour temps réel
- ❌ Écriture disque peut saturer l'IO

### RedisTimeSeries + InfluxDB
- ✅ Meilleur des deux mondes
- ✅ Temps réel (Redis) + Historique (InfluxDB)
- ✅ Charge répartie : RAM pour hot data, disque pour cold data

### Multi-Pi
- ✅ Scalabilité horizontale
- ✅ Répartition de la charge (IO disque répartie)
- ✅ Redondance (si un Pi tombe, les autres continuent)
- ✅ Économique (plusieurs Pi 3B+ plutôt qu'un serveur puissant)

## Limitations et considérations

### Réseau entre Pi
- Latence réseau entre Pi 1 et Pi 2/3/4
- Prévoir réseau filaire (Ethernet) plutôt que WiFi
- Vérifier bande passante (USB 2 = ~35 Mo/s)

### Synchronisation
- Délai entre écriture Redis et InfluxDB (batch 5-10s)
- En cas de crash, risque de perte du buffer non flushé
- Solution : flush périodique + checkpointing

### RPi 3B+ limites
- 1 Go RAM : limiter RedisTimeSeries à 1-2 jours max
- USB 2 : bottleneck pour écritures InfluxDB si > 3k ticks/s
- CPU : peut être limitant si trop de paires simultanées

## Recommandations concrètes

### Configuration minimale (1 Pi)
- RedisTimeSeries : 1 jour de rétention
- InfluxDB : 7 jours sur disque dur USB
- Batch flush : toutes les 5 secondes
- Limiter à ~50 paires max

### Configuration recommandée (3 Pi)
- Pi 1 : RedisTimeSeries + orchestration (pas de disque nécessaire)
- Pi 2 : InfluxDB Binance + Coinbase (DD 250Go)
- Pi 3 : InfluxDB Kraken + autres (DD 250Go)
- Batch flush : toutes les 10 secondes
- Supporte ~100-150 paires

### Configuration optimale (4+ Pi)
- Pi 1 : Orchestrateur RedisTimeSeries
- Pi 2-N : InfluxDB par exchange ou par groupe de cryptos
- Pi N+1 : Pi de backup/archive (sync périodique depuis les autres)

## Commandes d'installation

### Pi 1 (RedisTimeSeries)

```bash
# Installer Redis
sudo apt update
sudo apt install redis-server

# Installer RedisTimeSeries
git clone https://github.com/RedisTimeSeries/RedisTimeSeries.git
cd RedisTimeSeries
make setup
make build

# Configurer Redis pour RedisTimeSeries
sudo nano /etc/redis/redis.conf
# Ajouter: loadmodule /path/to/redistimeseries.so
```

### Pi 2/3/4 (InfluxDB)

```bash
# Installer InfluxDB 1.8 (ARM)
wget https://dl.influxdata.com/influxdb/releases/influxdb_1.8.10_linux_armhf.tar.gz
tar xvfz influxdb_1.8.10_linux_armhf.tar.gz
sudo cp influxdb-1.8.10-1/usr/bin/* /usr/local/bin/

# Créer config
sudo mkdir -p /etc/influxdb
sudo influxd config > /etc/influxdb/influxdb.conf

# Démarrer InfluxDB
sudo influxd -config /etc/influxdb/influxdb.conf
```

## Optimisations de performance

### Redis (node6.lan)

Pour supporter beaucoup de connexions simultanees, Redis a ete optimise :

- `maxclients` : 10000 (au lieu de 100)
- `timeout` : 0 (desactive pour eviter les deconnexions)
- `tcp-keepalive` : 300 secondes
- `protected-mode` : no
- Limites systeme : NOFILE=65535, NPROC=32768
- Firewall : Port 6379 ouvert

**Script d'optimisation :**
```powershell
.\scripts\redis\fix_redis_connections_simple.ps1
```

### InfluxDB (node8.lan)

Optimise pour les requetes frequentes :

- `max-concurrent-queries` : 100 (au lieu de 10)
- `query-timeout` : 60s
- `max-select-point` : 100M points
- `max-select-series` : 50000

**Script d'optimisation :**
```powershell
.\scripts\influxdb\optimize_influxdb_node8_safe.ps1
```

### InfluxDB Historique (node6.lan)

Optimise specifiquement pour le stockage long terme :

- `max-concurrent-queries` : 20 (moins que node8)
- `query-timeout` : 300s (plus long pour requetes historiques)
- `max-select-point` : 500M points
- `cache-max-memory-size` : 500MB
- `compact-full-write-cold-duration` : 24h (compaction quotidienne)

**Script d'optimisation :**
```powershell
.\scripts\influxdb\optimize_influxdb_histo_node6.ps1
```

## Tests de performance

### Test de connexions simultanees

Test simple pour verifier que les optimisations fonctionnent :

```powershell
# Test avec 50 connexions
.\scripts\tools\test_connections.ps1 -Connections 50
```

### Test complet avec operations

Test complet avec ecritures et lectures :

```powershell
# Test avec 100 connexions et 100 operations par connexion
.\scripts\tools\test_db_concurrent.ps1 -Connections 100 -OpsPerConnection 100
```

Ce test verifie :
- Redis (node6.lan)
- InfluxDB (node8.lan)
- InfluxDB Historique (node6.lan)

**Documentation complete :** Voir `docs/scripts/scripts_db_tests.md` et `docs/scripts/scripts_db_optimization.md`

## Prochaines etapes

1. Decider de l'architecture (1 Pi, 3 Pi, ou plus)
2. Installer RedisTimeSeries sur Pi 1
3. Installer InfluxDB sur chaque Pi avec disque
4. Optimiser les configurations (voir scripts d'optimisation)
5. Developper le code de collecte CCXT → RedisTimeSeries
6. Developper le sync RedisTimeSeries → InfluxDB
7. Configurer les agregations continues (bougies)
8. Tester avec quelques paires avant de scaler
9. Verifier les performances avec les scripts de test

