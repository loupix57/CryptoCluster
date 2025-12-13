# Guide CLI InfluxDB

Comment utiliser la CLI InfluxDB pour voir les données historiques.

## Connexion

InfluxDB historique est sur `node6.lan:8086` avec la base `crypto_histo`.

### Depuis Windows (via SSH)

```powershell
# Se connecter au node6
ssh pi@node6.lan

# Une fois connecté, utiliser la CLI InfluxDB
influx -database 'crypto_histo' -execute 'SHOW SERIES'
```

### Depuis le node6 directement

```bash
# Lister toutes les séries (paires/timeframes disponibles)
influx -database 'crypto_histo' -execute 'SHOW SERIES'

# Compter le nombre total de points de données
influx -database 'crypto_histo' -execute 'SELECT COUNT(*) FROM candles'

# Voir les séries avec plus de détails
influx -database 'crypto_histo' -execute 'SHOW SERIES' -format column
```

## Requêtes utiles

### Lister toutes les paires disponibles

```bash
influx -database 'crypto_histo' -execute "SHOW SERIES" | grep -o "symbol=[^,]*" | sort -u
```

### Compter les données par paire

```bash
influx -database 'crypto_histo' -execute "SELECT COUNT(*) FROM candles GROUP BY symbol"
```

### Voir les données d'une paire spécifique

```bash
# Dernières 10 bougies de BTC/EUR en 1h
influx -database 'crypto_histo' -execute "SELECT * FROM candles WHERE symbol='BTC/EUR' AND timeframe='1h' ORDER BY time DESC LIMIT 10"

# Premières et dernières dates pour une paire
influx -database 'crypto_histo' -execute "SELECT FIRST(time), LAST(time) FROM candles WHERE symbol='BTC/EUR' AND timeframe='1h'"
```

### Voir toutes les timeframes disponibles pour une paire

```bash
influx -database 'crypto_histo' -execute "SHOW SERIES WHERE symbol='BTC/EUR'"
```

### Compter les données par timeframe

```bash
influx -database 'crypto_histo' -execute "SELECT COUNT(*) FROM candles GROUP BY timeframe"
```

### Voir les données d'une période spécifique

```bash
# Données du dernier jour
influx -database 'crypto_histo' -execute "SELECT * FROM candles WHERE symbol='BTC/EUR' AND timeframe='1h' AND time >= now() - 1d ORDER BY time DESC"

# Données d'une date spécifique (format ISO)
influx -database 'crypto_histo' -execute "SELECT * FROM candles WHERE symbol='BTC/EUR' AND timeframe='1h' AND time >= '2024-12-01T00:00:00Z' AND time <= '2024-12-02T00:00:00Z' ORDER BY time ASC"
```

### Statistiques globales

```bash
# Nombre total de points
influx -database 'crypto_histo' -execute "SELECT COUNT(*) FROM candles"

# Nombre de séries uniques (combinaisons exchange/symbol/timeframe)
influx -database 'crypto_histo' -execute "SHOW SERIES" | wc -l

# Période couverte (première et dernière date)
influx -database 'crypto_histo' -execute "SELECT FIRST(time) as first_time, LAST(time) as last_time FROM candles"
```

## Format de sortie

### Format colonne (par défaut, lisible)

```bash
influx -database 'crypto_histo' -execute "SELECT * FROM candles WHERE symbol='BTC/EUR' LIMIT 5" -format column
```

### Format CSV

```bash
influx -database 'crypto_histo' -execute "SELECT * FROM candles WHERE symbol='BTC/EUR' LIMIT 5" -format csv
```

### Format JSON

```bash
influx -database 'crypto_histo' -execute "SELECT * FROM candles WHERE symbol='BTC/EUR' LIMIT 5" -format json
```

## Exemples pratiques

### Vérifier qu'une paire a des données

```bash
influx -database 'crypto_histo' -execute "SELECT COUNT(*) FROM candles WHERE symbol='BTC/EUR' AND timeframe='1h'"
```

### Voir les paires avec le plus de données

```bash
influx -database 'crypto_histo' -execute "SELECT COUNT(*) as count FROM candles GROUP BY symbol ORDER BY count DESC LIMIT 10"
```

### Vérifier la dernière bougie enregistrée

```bash
influx -database 'crypto_histo' -execute "SELECT * FROM candles ORDER BY time DESC LIMIT 1"
```

### Voir toutes les exchanges disponibles

```bash
influx -database 'crypto_histo' -execute "SHOW SERIES" | grep -o "exchange=[^,]*" | sort -u
```

## Notes

- Si InfluxDB nécessite une authentification, ajoutez `-username` et `-password`
- Pour une connexion distante depuis Windows, utilisez `-host node6.lan -port 8086`
- Les requêtes sont en InfluxQL (pas SQL standard)

