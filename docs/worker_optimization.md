# Optimisation des Workers - Cache des Indicateurs

## Problème

À chaque nouveau tick, la bougie (chandelle) change, et donc les indicateurs doivent être recalculés. Sans optimisation, cela signifie :
- Recalcul de TOUS les indicateurs à chaque tick
- Requêtes InfluxDB répétées pour les mêmes données
- Calculs pandas coûteux inutiles
- Surcharge CPU sur les workers

## Solution : Système de Cache

### Principe

1. **Détection de changement de bougie** : On calcule un hash de la dernière bougie (close, volume, time)
2. **Cache des indicateurs** : Si la bougie n'a pas changé, on récupère l'indicateur depuis le cache
3. **Recalcul uniquement si nécessaire** : On ne recalcule que si la bougie a effectivement changé

### Architecture

```
Nouveau tick → Bougie mise à jour dans InfluxDB
    ↓
Worker appelé pour calculer indicateur
    ↓
Vérifier hash de la dernière bougie (Redis)
    ↓
Bougie changée ? 
    ├─ NON → Retourner depuis cache (ultra rapide)
    └─ OUI → Recalculer indicateur
              ↓
              Stocker dans cache + RedisTimeSeries
```

## Implémentation

### Module `indicator_cache.py`

Le module `exchanges/workers/indicator_cache.py` fournit :

- **`IndicatorCache`** : Classe pour gérer le cache
  - `has_candle_changed()` : Vérifie si la bougie a changé
  - `get_cached_indicator()` : Récupère un indicateur depuis le cache
  - `set_cached_indicator()` : Stocke un indicateur dans le cache
  - `compute_candle_hash()` : Calcule le hash d'une bougie

### Format du Cache

**Clés Redis** :
- Hash de bougie : `candle_hash:{exchange}:{symbol}:{timeframe}`
- Cache indicateur : `indicator_cache:{exchange}:{symbol}:{timeframe}:{indicator_name}`

**TTL** : 1 heure par défaut (configurable)

### Hash de Bougie

Le hash est calculé à partir de :
- `close` : Prix de clôture
- `volume` : Volume
- `time` : Timestamp de la bougie

Si l'une de ces valeurs change, le hash change, et on sait qu'il faut recalculer.

## Utilisation

### Dans les Workers

Le worker `calculate_indicator_worker` utilise maintenant automatiquement le cache :

```python
# Vérifier le cache avant de calculer
cache = IndicatorCache(redis_host=redis_host, redis_port=redis_port)

# Récupérer la dernière bougie
last_candle = points[0]

# Vérifier si la bougie a changé
if not cache.has_candle_changed(exchange_id, symbol, timeframe, last_candle):
    # Pas de changement, récupérer depuis le cache
    cached = cache.get_cached_indicator(...)
    if cached:
        return cached  # Retour immédiat, pas de calcul !
```

### Résultat

Le worker retourne maintenant un champ `cached` :
- `cached: True` : Indicateur récupéré depuis le cache (ultra rapide)
- `cached: False` : Indicateur recalculé (normal)

## Avantages

1. **Performance** : Évite les recalculs inutiles
2. **Réduction CPU** : Moins de calculs pandas
3. **Réduction I/O** : Moins de requêtes InfluxDB
4. **Temps de réponse** : Cache = réponse instantanée
5. **Scalabilité** : Permet de gérer plus de symboles sans surcharge

## Cas d'Usage

### Scénario 1 : Bougie non changée

```
Tick 1 → Bougie 1m créée → Indicateur calculé → Cache mis à jour
Tick 2 → Bougie 1m toujours ouverte → Cache hit → Pas de calcul
Tick 3 → Bougie 1m toujours ouverte → Cache hit → Pas de calcul
...
Tick 60 → Bougie 1m fermée → Nouvelle bougie → Recalcul nécessaire
```

### Scénario 2 : Bougie changée

```
Tick 1 → Bougie 1m créée → Indicateur calculé
Tick 2 → Bougie 1m toujours ouverte → Cache hit
Tick 3 → Bougie 1m fermée → Nouvelle bougie → Hash change → Recalcul
```

## Configuration

### TTL du Cache

Par défaut : 1 heure. Modifiable dans `IndicatorCache.__init__()` :

```python
cache = IndicatorCache(redis_host='localhost', redis_port=6379)
cache.default_ttl = 7200  # 2 heures
```

### Invalidation Manuelle

Pour forcer un recalcul :

```python
cache.invalidate_cache(exchange_id, symbol, timeframe)
```

## Métriques

Pour mesurer l'efficacité du cache, le worker retourne `cached: True/False`.

On peut calculer :
- **Taux de cache hit** : Nombre de `cached: True` / Total
- **Économie CPU** : Réduction des calculs
- **Temps de réponse moyen** : Cache vs Recalcul

## Limitations

1. **TTL** : Le cache expire après 1 heure (pour éviter les données obsolètes)
2. **Redis requis** : Le cache nécessite Redis (mais c'est déjà utilisé pour RedisTimeSeries)
3. **Hash simple** : Le hash utilise seulement close/volume/time (suffisant pour détecter les changements)

## Prochaines Optimisations

1. **Calcul incrémental** : Pour RSI/SMA, on pourrait calculer de manière incrémentale
2. **Agrégation RedisTimeSeries** : Utiliser les fonctions d'agrégation de RedisTimeSeries
3. **Batch processing** : Grouper les calculs par timeframe
4. **Pré-calcul** : Calculer les indicateurs en arrière-plan avant qu'ils ne soient demandés

