# API FastAPI - CryptoCluster

API REST et WebSocket pour le système de trading crypto.

## Installation

```bash
conda activate cryptocluster
pip install -r api/requirements.txt
```

## Démarrage

```bash
# Depuis la racine du projet
conda activate cryptocluster
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

L'API sera accessible sur :
- API : http://localhost:8000
- Documentation : http://localhost:8000/docs
- Alternative docs : http://localhost:8000/redoc

## Structure

```
api/
├── main.py              # Point d'entrée FastAPI
├── config.py            # Configuration
├── models/              # Modèles Pydantic
│   └── schemas.py
├── services/            # Services (InfluxDB, Redis)
│   ├── influx_service.py
│   └── redis_service.py
└── routers/             # Routes API
    ├── health.py        # Health checks
    ├── candles.py       # Bougies OHLCV
    ├── strategies.py    # Stratégies
    ├── signals.py       # Signaux
    └── websocket.py     # WebSocket temps réel
```

## Endpoints

### Health
- `GET /api/health` - État de santé de l'API

### Bougies
- `GET /api/candles` - Récupère les bougies
- `GET /api/candles/latest` - Dernière bougie
- `GET /api/exchanges` - Liste des exchanges
- `GET /api/symbols` - Liste des symboles

### Stratégies
- `GET /api/strategies` - Liste des stratégies
- `GET /api/strategies/{name}` - Détails d'une stratégie

### Signaux
- `GET /api/signals` - Liste des signaux
- `GET /api/signals/latest` - Dernier signal

### WebSocket
- `WS /api/ws/ticker/{exchange}/{symbol}` - Ticker en temps réel
- `WS /api/ws/signals` - Signaux en temps réel

## Exemples d'utilisation

### Récupérer des bougies

```bash
curl "http://localhost:8000/api/candles?exchange=binance&symbol=BTC/USDT&timeframe=1h&limit=100"
```

### WebSocket (JavaScript)

```javascript
const ws = new WebSocket('ws://localhost:8000/api/ws/ticker/binance/BTC/USDT');

ws.onmessage = (event) => {
    const data = JSON.parse(event.data);
    console.log('Ticker:', data);
};
```

## Configuration

Les variables d'environnement sont chargées depuis `.env` ou les variables système :
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`
- `INFLUX_HOST`, `INFLUX_PORT`, `INFLUX_DATABASE`
- `API_HOST`, `API_PORT`

