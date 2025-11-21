# Exemples de commandes curl pour tester l'API

Ce fichier contient des exemples de commandes curl pour tester manuellement les endpoints de l'API.

## Configuration

Par défaut, l'API tourne sur `http://localhost:8000`. Si ton API tourne ailleurs, remplace l'URL dans les exemples.

## Health Check

```bash
# Vérifier l'état de l'API et des services
curl -X GET "http://localhost:8000/api/health" \
  -H "Accept: application/json"
```

## Root Endpoint

```bash
# Point d'entrée de l'API
curl -X GET "http://localhost:8000/" \
  -H "Accept: application/json"
```

## Candles Endpoints

### Liste des exchanges disponibles

```bash
curl -X GET "http://localhost:8000/api/exchanges" \
  -H "Accept: application/json"
```

### Liste des symboles pour un exchange

```bash
# Pour Binance
curl -X GET "http://localhost:8000/api/symbols?exchange=binance" \
  -H "Accept: application/json"

# Pour Kraken
curl -X GET "http://localhost:8000/api/symbols?exchange=kraken" \
  -H "Accept: application/json"
```

### Récupérer des bougies

```bash
# Bougies BTC/USDT sur Binance, timeframe 1h, 10 dernières bougies
curl -X GET "http://localhost:8000/api/candles?exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=10" \
  -H "Accept: application/json"

# Bougies ETH/USDT sur Binance, timeframe 1d, 5 dernières bougies
curl -X GET "http://localhost:8000/api/candles?exchange=binance&symbol=ETH/USDT&timeframe=1d&limit=5" \
  -H "Accept: application/json"

# Bougies avec filtre de date (format ISO)
curl -X GET "http://localhost:8000/api/candles?exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=100&start_time=2024-01-01T00:00:00Z&end_time=2024-01-02T00:00:00Z" \
  -H "Accept: application/json"
```

### Dernière bougie

```bash
# Dernière bougie BTC/USDT sur Binance, timeframe 1h
curl -X GET "http://localhost:8000/api/candles/latest?exchange=binance&symbol=BTC/USDT&timeframe=1h" \
  -H "Accept: application/json"

# Dernière bougie ETH/USDT sur Binance, timeframe 1m
curl -X GET "http://localhost:8000/api/candles/latest?exchange=binance&symbol=ETH/USDT&timeframe=1m" \
  -H "Accept: application/json"
```

## Strategies Endpoints

### Liste des stratégies disponibles

```bash
curl -X GET "http://localhost:8000/api/strategies" \
  -H "Accept: application/json"
```

### Détails d'une stratégie spécifique

```bash
# Stratégie Engulfing
curl -X GET "http://localhost:8000/api/strategies/engulfing" \
  -H "Accept: application/json"

# Stratégie Hammer/Shooting Star
curl -X GET "http://localhost:8000/api/strategies/hammer_shooting_star" \
  -H "Accept: application/json"

# Stratégie Three Soldiers/Crows
curl -X GET "http://localhost:8000/api/strategies/three_soldiers_crows" \
  -H "Accept: application/json"
```

## Signals Endpoints

### Liste des signaux

```bash
# Tous les signaux (limite par défaut: 100)
curl -X GET "http://localhost:8000/api/signals" \
  -H "Accept: application/json"

# Signaux avec limite
curl -X GET "http://localhost:8000/api/signals?limit=10" \
  -H "Accept: application/json"

# Filtrer par exchange
curl -X GET "http://localhost:8000/api/signals?exchange=binance" \
  -H "Accept: application/json"

# Filtrer par symbole
curl -X GET "http://localhost:8000/api/signals?symbol=BTC/USDT" \
  -H "Accept: application/json"

# Filtrer par type de signal
curl -X GET "http://localhost:8000/api/signals?signal_type=BUY" \
  -H "Accept: application/json"

# Filtrer par plusieurs critères
curl -X GET "http://localhost:8000/api/signals?exchange=binance&symbol=BTC/USDT&signal_type=BUY&limit=5" \
  -H "Accept: application/json"
```

### Dernier signal

```bash
# Dernier signal (tous exchanges et symboles)
curl -X GET "http://localhost:8000/api/signals/latest" \
  -H "Accept: application/json"

# Dernier signal pour un exchange spécifique
curl -X GET "http://localhost:8000/api/signals/latest?exchange=binance" \
  -H "Accept: application/json"

# Dernier signal pour un symbole spécifique
curl -X GET "http://localhost:8000/api/signals/latest?symbol=BTC/USDT" \
  -H "Accept: application/json"
```

## Tests d'erreurs

### Endpoint inexistant (devrait retourner 404)

```bash
curl -X GET "http://localhost:8000/api/inexistant" \
  -H "Accept: application/json"
```

### Candles sans paramètres requis (devrait retourner 422)

```bash
curl -X GET "http://localhost:8000/api/candles" \
  -H "Accept: application/json"
```

### Candles avec limite invalide (devrait retourner 400)

```bash
curl -X GET "http://localhost:8000/api/candles?exchange=binance&symbol=BTC/USDT&limit=100000" \
  -H "Accept: application/json"
```

## Formatage des réponses JSON

Pour avoir une sortie JSON formatée et colorée, tu peux utiliser `jq` :

```bash
# Installer jq (sur Ubuntu/Debian)
sudo apt-get install jq

# Utiliser jq pour formater la réponse
curl -X GET "http://localhost:8000/api/health" \
  -H "Accept: application/json" | jq

# Ou avec coloration
curl -X GET "http://localhost:8000/api/strategies" \
  -H "Accept: application/json" | jq '.'
```

## WebSocket (avec wscat)

Les endpoints WebSocket nécessitent un client WebSocket. Tu peux utiliser `wscat` :

```bash
# Installer wscat
npm install -g wscat

# Se connecter au WebSocket ticker
wscat -c "ws://localhost:8000/api/ws/ticker/binance/BTC/USDT"

# Se connecter au WebSocket signals
wscat -c "ws://localhost:8000/api/ws/signals"
```

## Notes

- Sur Windows PowerShell, utilise `Invoke-WebRequest` au lieu de `curl` (ou utilise le script PowerShell fourni)
- Les paramètres de requête doivent être encodés en URL (les espaces deviennent `%20`, etc.)
- Pour les dates, utilise le format ISO 8601 : `2024-01-01T00:00:00Z`

