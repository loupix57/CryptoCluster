# Commandes RedisTimeSeries pour voir les données

## Voir les dernières valeurs d'une série

```bash
# Voir les 10 dernières valeurs de la série price
redis-cli TS.RANGE tick:binance:BTC/USDT:price - + COUNT 10

# Voir les valeurs de la dernière heure (en millisecondes)
redis-cli TS.RANGE tick:binance:BTC/USDT:price $(($(date +%s) - 3600))000 $(date +%s)000

# Voir les valeurs de la dernière minute
redis-cli TS.RANGE tick:binance:BTC/USDT:price $(($(date +%s) - 60))000 $(date +%s)000

# Voir toutes les valeurs (attention: peut être long)
redis-cli TS.RANGE tick:binance:BTC/USDT:price - +
```

## Voir les informations d'une série

```bash
# Informations sur la série (métadonnées)
redis-cli TS.INFO tick:binance:BTC/USDT:price

# Voir la dernière valeur
redis-cli TS.GET tick:binance:BTC/USDT:price
```

## Exemples pratiques

```bash
# Voir les 5 dernières valeurs de BTC/USDT
redis-cli TS.RANGE tick:binance:BTC/USDT:price - + COUNT 5

# Voir les valeurs de la dernière heure avec format lisible
redis-cli TS.RANGE tick:binance:BTC/USDT:price $(($(date +%s) - 3600))000 $(date +%s)000 | head -20

# Voir les informations de la série
redis-cli TS.INFO tick:binance:BTC/USDT:price
```

## Format de sortie

TS.RANGE retourne une liste de tuples `[timestamp, value]`:
- `timestamp`: timestamp en millisecondes
- `value`: valeur numérique

Pour convertir le timestamp en date lisible:
```bash
# Exemple: convertir 1732312345000 en date
date -d @1732312345
```

