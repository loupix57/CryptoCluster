# Architecture API FastAPI

Documentation de l'architecture de l'API FastAPI pour CryptoCluster.
Compatible Python 3.9 pour Raspberry Pi 2B+.

## Vue d'ensemble

L'API FastAPI expose les données de trading (bougies, signaux, stratégies) via des endpoints REST et WebSocket pour le temps réel.

## Structure

```
api/
├── main.py                 # Point d'entrée FastAPI
├── config.py               # Configuration (évite pydantic-settings pour Python 3.9)
├── requirements.txt        # Dépendances API
├── README.md               # Documentation rapide
│
├── models/                 # Modèles Pydantic
│   └── schemas.py         # Schémas de données (Candle, Signal, etc.)
│
├── services/               # Services de données
│   ├── influx_service.py  # Accès à InfluxDB (bougies historiques)
│   └── redis_service.py   # Accès à Redis (données temps réel)
│
└── routers/               # Routes API
    ├── health.py          # Health checks
    ├── candles.py         # Endpoints bougies OHLCV
    ├── strategies.py      # Endpoints stratégies
    ├── signals.py         # Endpoints signaux
    └── websocket.py       # WebSocket temps réel
```

## Endpoints REST

### Health
- `GET /api/health` - Vérifie l'état de l'API et des services (Redis, InfluxDB)

### Bougies
- `GET /api/candles` - Récupère les bougies OHLCV
  - Paramètres: `exchange`, `symbol`, `timeframe`, `limit`, `start_time`, `end_time`
- `GET /api/candles/latest` - Dernière bougie
- `GET /api/exchanges` - Liste des exchanges disponibles
- `GET /api/symbols?exchange=binance` - Liste des symboles

### Stratégies
- `GET /api/strategies` - Liste des stratégies disponibles
- `GET /api/strategies/{name}` - Détails d'une stratégie

### Signaux
- `GET /api/signals` - Liste des signaux (filtres: exchange, symbol, signal_type)
- `GET /api/signals/latest` - Dernier signal

## WebSocket

### Ticker en temps réel
- `WS /api/ws/ticker/{exchange}/{symbol}`
  - Envoie les mises à jour de prix en temps réel
  - Format: `{"type": "ticker", "exchange": "...", "symbol": "...", "price": 50000, ...}`

### Signaux en temps réel
- `WS /api/ws/signals`
  - Envoie les signaux de trading dès qu'ils sont générés
  - Format: `{"type": "signal", "signal": {...}}`

## Services

### InfluxService
Gère l'accès à InfluxDB pour les données historiques:
- `get_candles()` - Récupère les bougies
- `get_latest_candle()` - Dernière bougie
- `get_available_symbols()` - Symboles disponibles
- `get_available_exchanges()` - Exchanges disponibles

### RedisService
Gère l'accès à RedisTimeSeries pour les données temps réel:
- `get_latest_price()` - Dernier prix
- `get_latest_volume()` - Dernier volume
- `get_ticker()` - Ticker complet (prix + volume)

## Configuration

La configuration est dans `api/config.py`:
- Variables d'environnement ou valeurs par défaut
- Pas de pydantic-settings (trop lourd pour Raspberry Pi)
- Classe Settings simple compatible Python 3.9

## Compatibilité Python 3.9

Le code est adapté pour Python 3.9:
- Pas de type hints complexes (pas de `List[str]`, `Optional[Dict]`, etc.)
- Utilisation de `list`, `dict` au lieu de `List`, `Dict`
- Commentaires détaillés pour expliquer le code
- Pas de dépendances lourdes (pas de pydantic-settings)

## Démarrage

```bash
conda activate cryptocluster
pip install -r api/requirements.txt
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

L'API sera accessible sur:
- API: http://localhost:8000
- Documentation: http://localhost:8000/docs
- Alternative docs: http://localhost:8000/redoc

## Prochaines étapes

1. Implémenter Redis Pub/Sub pour les WebSocket (au lieu du polling)
2. Ajouter le stockage persistant des signaux (Redis ou base de données)
3. Ajouter l'authentification si nécessaire
4. Ajouter des endpoints pour les positions et trades
5. Optimiser les requêtes InfluxDB pour de meilleures performances

