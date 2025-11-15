# Interface Web CryptoCluster

Interface web de trading pour CryptoCluster, construite avec Next.js.

## Installation

```bash
cd web
npm install
```

## Démarrage

```bash
# Mode développement
npm run dev

# Production
npm run build
npm start
```

L'interface sera accessible sur http://localhost:3000

## Structure

```
web/
├── app/                    # Pages Next.js (App Router)
│   ├── page.tsx           # Page d'accueil (dashboard)
│   ├── chart/             # Page graphique
│   └── strategies/        # Page stratégies
├── components/             # Composants React
│   ├── Chart/             # Composant graphique TradingView
│   ├── Signals/           # Liste des signaux
│   └── Strategies/        # Gestion des stratégies
├── lib/                    # Utilitaires
│   ├── api/               # Services API
│   └── hooks/             # Hooks React (WebSocket, etc.)
└── styles/                # Styles globaux
```

## Configuration

Variables d'environnement (optionnel, valeurs par défaut dans next.config.js):
- `API_URL`: URL de l'API FastAPI (défaut: http://localhost:8000)
- `WS_URL`: URL WebSocket (défaut: ws://localhost:8000)

## Technologies

- **Next.js 14**: Framework React avec App Router
- **TradingView Lightweight Charts**: Graphiques de trading professionnels
- **Zustand**: State management léger
- **React Query**: Gestion des données API
- **Tailwind CSS**: Styles utilitaires
- **TypeScript**: Typage statique

