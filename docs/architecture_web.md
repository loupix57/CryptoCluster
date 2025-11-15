# Architecture Interface Web

Documentation de l'architecture de l'interface web Next.js pour CryptoCluster.

## Vue d'ensemble

Interface web moderne de trading construite avec Next.js 14, React 18, et TradingView Lightweight Charts. Permet de visualiser les données de trading en temps réel, gérer les stratégies et consulter les signaux.

## Structure

```
web/
├── app/                    # Pages Next.js (App Router)
│   ├── layout.tsx         # Layout principal avec navigation
│   ├── page.tsx           # Dashboard (page d'accueil)
│   ├── chart/             # Page graphique de trading
│   ├── strategies/        # Page gestion des stratégies
│   ├── providers.tsx      # Providers React Query
│   └── globals.css        # Styles globaux
│
├── components/             # Composants React réutilisables
│   ├── Chart/            # Composants graphiques
│   │   ├── TradingChart.tsx      # Graphique principal
│   │   └── ChartControls.tsx     # Contrôles du graphique
│   ├── Signals/          # Composants signaux
│   │   └── SignalsList.tsx
│   ├── Strategies/       # Composants stratégies
│   │   ├── StrategiesList.tsx
│   │   └── StrategiesOverview.tsx
│   └── Dashboard/        # Composants dashboard
│       └── PriceTicker.tsx
│
└── lib/                    # Utilitaires et services
    ├── api/               # Service API
    │   └── api.ts         # Fonctions pour appeler l'API REST
    └── hooks/             # Hooks React personnalisés
        ├── useWebSocket.ts    # Hook WebSocket générique
        └── useTicker.ts        # Hook spécialisé pour les tickers
```

## Technologies

- **Next.js 14**: Framework React avec App Router
- **React 18**: Bibliothèque UI
- **TypeScript**: Typage statique
- **TradingView Lightweight Charts**: Graphiques de trading professionnels
- **React Query**: Gestion des données API (cache, refetch, etc.)
- **Zustand**: State management (prévu pour plus tard)
- **Tailwind CSS**: Styles utilitaires
- **Axios**: Client HTTP pour les requêtes API

## Pages

### Dashboard (`/`)
Vue d'ensemble du système:
- Prix en temps réel (tickers)
- Vue d'ensemble des stratégies
- Signaux récents

### Graphiques (`/chart`)
Graphique de trading interactif:
- Bougies OHLCV
- Contrôles pour changer exchange/symbole/timeframe
- Intégration TradingView Lightweight Charts

### Stratégies (`/strategies`)
Gestion des stratégies:
- Liste de toutes les stratégies
- Activation/désactivation
- Configuration des paramètres

## Composants principaux

### TradingChart
Graphique de bougies avec TradingView Lightweight Charts:
- Charge les données depuis l'API
- Affiche les bougies OHLCV
- Supporte différents timeframes
- Thème sombre adapté au trading

### PriceTicker
Affiche le prix en temps réel:
- Utilise WebSocket pour les mises à jour
- Affiche le prix actuel
- Indicateur de connexion

### SignalsList
Liste des signaux de trading:
- Affiche BUY/SELL avec couleurs
- Force du signal (barre de progression)
- Raison et stratégie

## Services API

Le service API (`lib/api/api.ts`) expose toutes les fonctions pour communiquer avec l'API FastAPI:
- `getCandles()` - Récupère les bougies
- `getSignals()` - Récupère les signaux
- `getStrategies()` - Récupère les stratégies
- etc.

## Hooks personnalisés

### useWebSocket
Hook générique pour gérer les connexions WebSocket:
- Reconnexion automatique
- Gestion des erreurs
- Callbacks pour les événements

### useTicker
Hook spécialisé pour les tickers:
- Se connecte au canal WebSocket ticker
- Retourne les données formatées
- Gère la connexion/déconnexion

## WebSocket

L'interface se connecte aux WebSockets de l'API pour recevoir:
- **Tickers**: Mises à jour de prix en temps réel
  - URL: `ws://localhost:8000/api/ws/ticker/{exchange}/{symbol}`
- **Signaux**: Signaux de trading en temps réel
  - URL: `ws://localhost:8000/api/ws/signals`

## Configuration

Variables d'environnement (optionnel):
- `NEXT_PUBLIC_API_URL`: URL de l'API (défaut: http://localhost:8000)
- `NEXT_PUBLIC_WS_URL`: URL WebSocket (défaut: ws://localhost:8000)

## Démarrage

```bash
cd web
npm install
npm run dev
```

L'interface sera accessible sur http://localhost:3000

## Prochaines étapes

1. Ajouter les indicateurs techniques sur le graphique (RSI, MACD, etc.)
2. Ajouter les marqueurs de signaux sur le graphique
3. Implémenter l'activation/désactivation des stratégies
4. Ajouter la gestion des positions et trades
5. Ajouter des graphiques de performance
6. Améliorer le design avec plus d'animations

