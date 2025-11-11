# Vérification des données RedisTimeSeries

Guide pour vérifier que les données sont bien enregistrées dans RedisTimeSeries avec `redis-cli`.

## Connexion à Redis

```bash
# Sur node8.lan (où Redis est installé)
redis-cli

# Ou depuis une autre machine
redis-cli -h node8.lan -p 6379
```

## Structure des clés

Les données sont stockées avec le pattern suivant :
- Prix : `tick:{exchange_id}:{symbol}:price`
- Volume : `tick:{exchange_id}:{symbol}:volume`

Exemples :
- `tick:binance:BTC/USDT:price`
- `tick:binance:BTC/USDT:volume`
- `tick:binance:ETH/USDT:price`

## Commandes utiles

### 1. Lister toutes les clés RedisTimeSeries

```bash
# Lister toutes les clés qui commencent par "tick:"
KEYS tick:*

# Lister toutes les clés de prix
KEYS tick:*:price

# Lister toutes les clés de volume
KEYS tick:*:volume
```

### 2. Obtenir la dernière valeur (TS.GET)

```bash
# Dernière valeur de prix pour BTC/USDT sur Binance
TS.GET tick:binance:BTC/USDT:price

# Dernière valeur de volume
TS.GET tick:binance:BTC/USDT:volume
```

**Exemple de sortie :**
```
1) (integer) 1733390123456  # Timestamp en millisecondes
2) "67542.50"               # Valeur (prix en USDT)
```

### 3. Récupérer une plage de valeurs (TS.RANGE)

```bash
# Récupérer les 10 dernières valeurs
TS.RANGE tick:binance:BTC/USDT:price - +

# Récupérer les valeurs des 5 dernières minutes
# (remplacer TIMESTAMP par le timestamp actuel - 5 minutes en ms)
TS.RANGE tick:binance:BTC/USDT:price (TIMESTAMP-300000) +

# Récupérer toutes les valeurs d'aujourd'hui
# (remplacer TIMESTAMP_DEBUT_JOUR par le timestamp du début de journée)
TS.RANGE tick:binance:BTC/USDT:price TIMESTAMP_DEBUT_JOUR +
```

**Exemple de sortie :**
```
1) 1) (integer) 1733390123456
   2) "67542.50"
2) 1) (integer) 1733390124456
   2) "67543.20"
3) 1) (integer) 1733390125456
   2) "67541.80"
...
```

### 4. Informations sur une série (TS.INFO)

```bash
# Informations détaillées sur une série
TS.INFO tick:binance:BTC/USDT:price
```

**Exemple de sortie :**
```
 1) totalSamples          # Nombre total de points
 2) (integer) 1250
 3) memoryUsage          # Mémoire utilisée
 4) (integer) 4096
 5) firstTimestamp        # Premier timestamp
 6) (integer) 1733390123456
 7) lastTimestamp         # Dernier timestamp
 8) (integer) 1733390125456
 9) retentionTime         # Durée de rétention (3 jours = 259200000 ms)
10) (integer) 259200000
11) chunkCount           # Nombre de chunks
12) (integer) 1
13) labels               # Labels (métadonnées)
14) (empty array)
```

### 5. Comptage des points (TS.RANGE avec COUNT)

```bash
# Compter le nombre de points dans les dernières 10 minutes
TS.RANGE tick:binance:BTC/USDT:price (TIMESTAMP-600000) + COUNT 1000
```

### 6. Requêtes avec agrégation (TS.RANGE avec AGGREGATION)

```bash
# Moyenne des prix par minute (AGGREGATION avg)
TS.RANGE tick:binance:BTC/USDT:price (TIMESTAMP-3600000) + AGGREGATION avg 60000

# Minimum et maximum sur 1 heure
TS.RANGE tick:binance:BTC/USDT:price (TIMESTAMP-3600000) + AGGREGATION min 60000
TS.RANGE tick:binance:BTC/USDT:price (TIMESTAMP-3600000) + AGGREGATION max 60000
```

## Scripts utiles

### Vérifier rapidement toutes les séries

```bash
# Dans redis-cli
KEYS tick:*:price | xargs -I {} sh -c 'echo "=== {} ===" && TS.GET {}'
```

### Obtenir les statistiques de toutes les séries

```bash
for key in $(redis-cli KEYS "tick:*:price"); do
    echo "=== $key ==="
    redis-cli TS.INFO "$key"
    echo ""
done
```

### Vérifier les dernières valeurs de plusieurs paires

```bash
redis-cli TS.GET tick:binance:BTC/USDT:price
redis-cli TS.GET tick:binance:ETH/USDT:price
redis-cli TS.GET tick:binance:BNB/USDT:price
redis-cli TS.GET tick:binance:SOL/USDT:price
redis-cli TS.GET tick:binance:XRP/USDT:price
```

## Vérification depuis Python

Si tu veux vérifier depuis Python :

```python
import redis
from datetime import datetime

# Connexion à Redis
r = redis.Redis(host='node8.lan', port=6379, decode_responses=True)

# Dernière valeur
result = r.execute_command('TS.GET', 'tick:binance:BTC/USDT:price')
if result:
    timestamp_ms, value = result
    timestamp = datetime.fromtimestamp(timestamp_ms / 1000)
    print(f"Timestamp: {timestamp}")
    print(f"Prix: {value} USDT")

# Plage de valeurs
data = r.execute_command('TS.RANGE', 'tick:binance:BTC/USDT:price', '-', '+')
print(f"Nombre de points: {len(data)}")
for ts_ms, price in data[-10:]:  # 10 dernières valeurs
    ts = datetime.fromtimestamp(ts_ms / 1000)
    print(f"{ts}: {price} USDT")
```

## Dépannage

### Aucune clé trouvée

Si `KEYS tick:*` ne retourne rien :
1. Vérifie que le collector tourne : `python start_collector.py`
2. Vérifie les logs pour voir s'il y a des erreurs
3. Vérifie la connexion Redis : `redis-cli PING` (doit répondre `PONG`)

### Clés créées mais pas de valeurs

Si les clés existent mais `TS.GET` retourne `(nil)` :
1. Vérifie que les jobs de collecte fonctionnent (regarde les logs)
2. Vérifie que RedisTimeSeries est bien installé : `redis-cli MODULE LIST`
3. Vérifie que le module RedisTimeSeries est chargé

### Erreur "unknown command TS.*"

Si tu obtiens une erreur "unknown command TS.GET" :
1. RedisTimeSeries n'est pas installé ou chargé
2. Installe RedisTimeSeries : `redis-cli MODULE LOAD /path/to/redistimeseries.so`

