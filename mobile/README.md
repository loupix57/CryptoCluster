# CryptoCluster Mobile

Application mobile React Native (Expo) pour visualiser les graphiques financiers de cryptomonnaies.

## Fonctionnalités

- Graphiques candlestick interactifs
- Indicateurs techniques (RSI, MACD, Bollinger Bands)
- Sélection de symboles (BTC/USDT, ETH/USDT, etc.)
- Sélection de timeframes (1m, 5m, 15m, 1h, 4h, 1d)
- Interface moderne et responsive

## Installation

1. Installer les dépendances :

```bash
npm install
```

ou

```bash
yarn install
```

2. Démarrer l'application :

```bash
npm start
```

ou

```bash
expo start
```

3. Scanner le QR code avec l'application Expo Go sur votre téléphone, ou appuyer sur `a` pour Android ou `i` pour iOS dans l'émulateur.

## Structure du projet

```
mobile/
├── src/
│   ├── components/
│   │   ├── CandlestickChart/     # Composant de graphique candlestick
│   │   └── IndicatorsPanel/       # Panneau d'indicateurs techniques
│   └── lib/
│       └── mockData.ts           # Génération de données mockées
├── App.tsx                        # Composant principal
└── package.json
```

## Composants

### CandlestickChart

Affiche un graphique de chandelles (candlesticks) avec :
- Informations OHLC
- Statistiques 24h (High, Low)
- Variation de prix en temps réel
- Graphique SVG interactif

### IndicatorsPanel

Affiche les indicateurs techniques :
- RSI (Relative Strength Index)
- MACD (Moving Average Convergence Divergence)
- Bollinger Bands

## Développement

L'application utilise :
- React Native avec Expo
- react-native-svg pour les graphiques
- TypeScript pour la sécurité des types
- Données mockées pour le développement

## Notes

Les données sont actuellement mockées pour le développement. Pour connecter l'application à l'API réelle, il faudra :
1. Créer un service API dans `src/services/`
2. Remplacer les hooks de données mockées par des appels API
3. Gérer l'état de chargement et les erreurs

