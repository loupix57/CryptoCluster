# Architecture Complète - CryptoCluster Interface Web

Documentation complète de l'architecture API + Frontend pour CryptoCluster.

## Vue d'ensemble

L'architecture est divisée en deux parties principales:
1. **API FastAPI** (`api/`) - Backend REST + WebSocket
2. **Interface Web Next.js** (`web/`) - Frontend React

Les deux parties communiquent via:
- **REST API** pour les données historiques et la configuration
- **WebSocket** pour les données en temps réel

## Structure des branches

- `feature/api-backend` - API FastAPI complète
- `feature/web-frontend` - Interface web Next.js complète
- `main` - Branche principale (à merger les features)

## Architecture API

Voir [architecture_api.md](architecture_api.md) pour les détails.

### Points clés:
- FastAPI avec endpoints REST
- WebSocket pour temps réel
- Services InfluxDB et Redis
- Compatible Python 3.9 pour Raspberry Pi 2B+

### Endpoints principaux:
- `GET /api/candles` - Bougies OHLCV
- `GET /api/strategies` - Stratégies disponibles
- `GET /api/signals` - Signaux de trading
- `WS /api/ws/ticker/{exchange}/{symbol}` - Ticker temps réel
- `WS /api/ws/signals` - Signaux temps réel

## Architecture Web

Voir [architecture_web.md](architecture_web.md) pour les détails.

### Points clés:
- Next.js 14 avec App Router
- TradingView Lightweight Charts
- React Query pour les données
- WebSocket hooks personnalisés

### Pages principales:
- `/` - Dashboard (vue d'ensemble)
- `/chart` - Graphique de trading
- `/strategies` - Gestion des stratégies

## Installation et démarrage

### 1. API Backend

```bash
# Activer l'environnement conda
conda activate cryptocluster

# Installer les dépendances API
pip install -r api/requirements.txt

# Démarrer l'API
uvicorn api.main:app --host 0.0.0.0 --port 8000 --reload
```

L'API sera accessible sur:
- http://localhost:8000
- Documentation: http://localhost:8000/docs

### 2. Interface Web

```bash
cd web

# Installer les dépendances
npm install

# Démarrer en mode développement
npm run dev
```

L'interface sera accessible sur:
- http://localhost:3000

## Configuration

### API

Variables d'environnement (optionnel, valeurs par défaut dans `api/config.py`):
- `REDIS_HOST`, `REDIS_PORT`, `REDIS_DB`
- `INFLUX_HOST`, `INFLUX_PORT`, `INFLUX_DATABASE`
- `API_HOST`, `API_PORT`

### Web

Variables d'environnement (optionnel, valeurs par défaut dans `web/next.config.js`):
- `NEXT_PUBLIC_API_URL` - URL de l'API (défaut: http://localhost:8000)
- `NEXT_PUBLIC_WS_URL` - URL WebSocket (défaut: ws://localhost:8000)

## Flux de données

### Données historiques (REST)
1. Frontend appelle `GET /api/candles`
2. API récupère depuis InfluxDB
3. API retourne les données au frontend
4. Frontend affiche dans le graphique

### Données temps réel (WebSocket)
1. Frontend se connecte à `WS /api/ws/ticker/{exchange}/{symbol}`
2. API poll RedisTimeSeries (ou utilise Pub/Sub)
3. API envoie les mises à jour au frontend
4. Frontend met à jour l'affichage en temps réel

### Signaux de trading
1. Stratégies génèrent des signaux
2. Signaux stockés (Redis ou base de données)
3. API expose via REST (`GET /api/signals`)
4. API diffuse via WebSocket (`WS /api/ws/signals`)
5. Frontend affiche dans la liste des signaux

## Prochaines étapes

### API
1. Implémenter Redis Pub/Sub pour les WebSocket (au lieu du polling)
2. Ajouter le stockage persistant des signaux
3. Ajouter les tests (unitaire et intégration)
4. Ajouter l'authentification si nécessaire
5. Optimiser les requêtes InfluxDB

### Web
1. Ajouter les indicateurs techniques sur le graphique
2. Ajouter les marqueurs de signaux sur le graphique
3. Implémenter l'activation/désactivation des stratégies
4. Ajouter la gestion des positions et trades
5. Améliorer le design et les animations

## Tests

Les tests seront développés sur la branche `feature/api-backend`:
- Tests unitaires pour les services
- Tests d'intégration pour les endpoints
- Tests WebSocket

## Déploiement

### API
L'API peut être déployée avec:
- Uvicorn en production
- Gunicorn + Uvicorn workers
- Docker (à créer)

### Web
L'interface web peut être déployée avec:
- Vercel (recommandé pour Next.js)
- Docker
- Serveur Node.js classique

## Compatibilité

- **API**: Python 3.9, compatible Raspberry Pi 2B+
- **Web**: Node.js 18+ (peut tourner sur un serveur séparé)

## Documentation

- [Architecture API](architecture_api.md)
- [Architecture Web](architecture_web.md)
- [API README](../api/README.md)
- [Web README](../web/README.md)

