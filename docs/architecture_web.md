# Architecture Interface Web

Documentation de l'architecture de l'interface web Next.js pour CryptoCluster.

## Vue d'ensemble

Interface web moderne de trading construite avec Next.js 16, React 19, et ECharts. Permet de visualiser les données de trading en temps réel, gérer les stratégies et consulter les signaux avec des graphiques professionnels style TradingView.

## Structure

```
web/
├── app/                          # Pages Next.js (App Router)
│   ├── layout.tsx               # Layout principal
│   ├── page.tsx                 # Dashboard avec exemples de graphiques
│   ├── chart/                   # Page graphique plein écran
│   │   └── page.tsx             # Graphique en pleine page
│   ├── multi-charts/              # Dashboard multi-graphiques
│   │   └── page.tsx             # Page avec plusieurs graphiques
│   └── globals.css              # Styles globaux
│
├── components/                   # Composants React réutilisables
│   ├── FullScreenChart/         # Composant graphique modulaire
│   │   ├── FullScreenChart.tsx  # Composant principal
│   │   ├── useChartData.ts      # Hook pour les données
│   │   ├── useChartConfig.ts    # Hook pour la config ECharts
│   │   ├── types.ts             # Types TypeScript
│   │   └── index.ts             # Barrel export
│   ├── ExampleChart.tsx         # Composant wrapper pour exemples
│   └── ...                      # Autres composants
│
└── lib/                          # Utilitaires et services
    ├── mockData.ts              # Génération de données mockées
    └── ...                      # Autres utilitaires
```

## Technologies

- **Next.js 16**: Framework React avec App Router
- **React 19**: Bibliothèque UI
- **TypeScript**: Typage statique
- **ECharts**: Bibliothèque de graphiques open-source (remplace TradingView Lightweight Charts)
- **echarts-for-react**: Wrapper React pour ECharts
- **Tailwind CSS**: Styles utilitaires
- **Node.js / npm**: Gestion des dépendances

## Pages

### Dashboard Modulaire (`/`)
Page d'accueil avec système de dashboard modulaire:
- Combinaison de plusieurs composants sur une page fullscreen
- Système de grille responsive (12 colonnes) avec snap-to-grid
- Drag & drop des widgets avec feedback visuel
- Redimensionnement des widgets par poignée
- Sauvegarde automatique du layout dans localStorage
- Chargement automatique au démarrage avec spinner
- Widgets disponibles : CandlestickChart, IndicatorsPanel, StrategiesManager
- Menus interactifs pour ajouter des widgets et gérer les layouts

### Exemples (`/exemples`)
Page avec exemples de graphiques ECharts:
- Exemples de graphiques candlestick avec différents indicateurs
- Démonstrations des fonctionnalités (volume, moyennes mobiles, RSI, MACD, etc.)
- Style TradingView avec colonne de prix à droite et infos OHLC

### Graphique Plein Écran (`/chart`)
Graphique de trading en pleine page:
- Graphique candlestick avec moyenne mobile (MA 20)
- Histogramme de volume en dessous
- Informations OHLC et statistiques 24h en haut à gauche
- Prix actuel et timestamp en haut à droite
- Zoom et pan interactifs
- Tooltip détaillé avec toutes les informations

### Multi-Charts (`/multi-charts`)
Dashboard avec plusieurs graphiques simultanés:
- Grille responsive avec 6 graphiques différents
- Comparaison de différents actifs (BTC, ETH, BNB, SOL)
- Graphiques de différentes tailles selon l'importance
- Chaque graphique est indépendant avec ses propres données

## Composants principaux

### Dashboard
Composant de dashboard modulaire permettant de combiner plusieurs widgets sur une page fullscreen.

**Architecture:**
- **Système de grille**: Grille CSS responsive avec 12 colonnes
- **Drag & Drop**: Déplacement des widgets avec snap-to-grid
- **Redimensionnement**: Redimensionnement par poignée avec contraintes min/max
- **Sauvegarde automatique**: Layout sauvegardé automatiquement dans localStorage
- **Chargement automatique**: Restauration du layout au démarrage
- **Spinner de chargement**: Affichage pendant le chargement initial

**Fonctionnalités:**
- Ajout/suppression de widgets via menu interactif
- Minimisation/agrandissement des widgets
- Configuration individuelle par widget
- Gestion des collisions lors du déplacement
- Guide de grille visible pendant le drag
- Compteur de widgets en temps réel

**Widgets supportés:**
- `candlestick-chart`: Graphique de chandelles avec contrôles
- `indicators-panel`: Panneau d'indicateurs techniques
- `strategies-manager`: Gestionnaire de stratégies
- Placeholders pour futurs widgets (price-prediction, anomaly-detection, etc.)

**Structure:**
```
Dashboard/
├── Dashboard.tsx              # Composant principal
├── WidgetCard.tsx             # Carte d'affichage d'un widget
├── WidgetRenderer.tsx         # Rendu des différents widgets
├── DashboardControls.tsx      # Contrôles interactifs
├── widgetConfigs.ts          # Configuration des widgets
├── types.ts                  # Types TypeScript
└── index.ts                  # Barrel export
```

### FullScreenChart
Composant graphique modulaire et réutilisable avec architecture propre:

**Architecture:**
- **Séparation des responsabilités**: Données, configuration et présentation séparées
- **Hooks personnalisés**: `useChartData` pour les données, `useChartConfig` pour la config ECharts
- **Pattern Builder**: Fonctions de construction modulaires pour chaque partie de la config
- **Type Safety**: Types TypeScript centralisés dans `types.ts`

**Fonctionnalités:**
- Mode plein écran (`fullScreen={true}`) ou conteneur (`fullScreen={false}`)
- Personnalisation: prix de départ, symbole, hauteur
- Graphique candlestick avec moyenne mobile
- Histogramme de volume coloré selon la direction
- Annotations graphiques: infos OHLC, statistiques 24h, prix actuel
- Tooltip détaillé avec formatage professionnel
- Zoom et pan intégrés (dataZoom)
- Style TradingView-like avec thème sombre

**Props:**
```typescript
interface ChartProps {
  fullScreen?: boolean      // Mode plein écran (défaut: true)
  height?: string | number  // Hauteur si fullScreen=false
  className?: string        // Classes CSS supplémentaires
  startPrice?: number       // Prix de départ pour génération données
  symbol?: string          // Symbole à afficher (ex: "BTC/USDT")
}
```

**Structure interne:**
```
FullScreenChart/
├── FullScreenChart.tsx    # Composant principal (Container/Presentational)
├── useChartData.ts        # Hook: génération et calcul des données
├── useChartConfig.ts      # Hook: construction config ECharts
├── types.ts              # Types TypeScript
└── index.ts              # Barrel export
```

### ExampleChart
Composant wrapper pour afficher des exemples de graphiques avec titre et description.

### Fonctions utilitaires (lib/mockData.ts)
Génération de données mockées pour les exemples:
- `generateCandles()`: Génère des bougies OHLC
- `convertToEChartsFormat()`: Convertit au format ECharts
- `buildSimpleMovingAverage()`: Calcule les moyennes mobiles
- `calculateRSI()`, `calculateMACD()`, `calculateBollingerBands()`: Indicateurs techniques
- `generateVolumes()`: Génère des volumes
- `generateMetadata()`: Génère les métadonnées (symbol, exchange, timeframe)

## Hooks personnalisés

### useChartData
Hook pour gérer toutes les données du graphique:
- Génère les bougies mockées
- Calcule les indicateurs (moyennes mobiles, volumes)
- Calcule les statistiques (change, changePercent, high24h, low24h, volume24h)
- Génère les métadonnées (symbol, exchange, timeframe)
- Retourne `chartData` et `chartInfo` typés

**Paramètres optionnels:**
- `startPrice`: Prix de départ pour la génération (défaut: 42000)
- `customSymbol`: Symbole personnalisé à afficher

### useChartConfig
Hook pour générer la configuration ECharts complète:
- Prend `chartData` et `chartInfo` en paramètres
- Construit la configuration ECharts avec des fonctions modulaires:
  - `buildGraphicElements()`: Annotations et textes
  - `buildXAxis()`: Configuration des axes X
  - `buildYAxis()`: Configuration des axes Y
  - `buildDataZoom()`: Configuration du zoom
  - `buildSeries()`: Séries de données (candlestick, ligne, barres)
  - `buildTooltip()`: Configuration du tooltip
- Retourne un `EChartsOption` complet et typé

## Design Patterns utilisés

### Custom Hooks Pattern
Séparation de la logique métier dans des hooks réutilisables:
- `useChartData`: Logique de données
- `useChartConfig`: Logique de configuration

### Builder Pattern
Construction modulaire de la configuration ECharts via des fonctions dédiées.

### Separation of Concerns
- **Données**: `useChartData`
- **Configuration**: `useChartConfig`
- **Présentation**: `FullScreenChart`

### Type Safety
Types TypeScript centralisés pour garantir la cohérence.

### Barrel Export
Export centralisé via `index.ts` pour des imports propres.

## Configuration ECharts

Le composant utilise ECharts avec une configuration optimisée pour le trading:

**Caractéristiques:**
- Thème sombre professionnel (couleurs TradingView-like)
- Grids multiples pour prix et volume
- Axes Y à droite pour le prix
- DataZoom pour zoom et pan interactifs
- Tooltip personnalisé avec formatage détaillé
- Graphic elements pour annotations (OHLC, prix, stats 24h)
- Split areas pour meilleure lisibilité

**Séries supportées:**
- Candlestick: Bougies OHLC avec couleurs vert/rouge
- Line: Moyennes mobiles et indicateurs
- Bar: Histogramme de volume coloré

## Configuration

### Package.json
- **overrides**: Force la dernière version de `baseline-browser-mapping` pour éviter les avertissements

### Variables d'environnement (optionnel, pour intégration future API):
- `NEXT_PUBLIC_API_URL`: URL de l'API (défaut: http://localhost:8000)
- `NEXT_PUBLIC_WS_URL`: URL WebSocket (défaut: ws://localhost:8000)

## Démarrage

```bash
cd web
npm install
npm run dev
```

L'interface sera accessible sur http://localhost:3000

## Utilisation

### Composant FullScreenChart

**Mode plein écran:**
```tsx
import { FullScreenChart } from '@/components/FullScreenChart'

export default function ChartPage() {
  return <FullScreenChart />
}
```

**Mode conteneur (dans une grille):**
```tsx
<FullScreenChart 
  fullScreen={false} 
  height="500px" 
  startPrice={42000}
  symbol="BTC/USDT"
/>
```

### Personnalisation

Chaque instance du composant peut avoir ses propres données:
- Prix de départ différent via `startPrice`
- Symbole personnalisé via `symbol`
- Hauteur personnalisée via `height`
- Classes CSS supplémentaires via `className`

## Prochaines étapes

1. ✅ Graphiques candlestick avec ECharts (fait)
2. ✅ Composant modulaire réutilisable (fait)
3. ✅ Page multi-charts (fait)
4. ✅ Indicateurs techniques (RSI, MACD, Bollinger) - exemples sur page d'accueil
5. ✅ Dashboard modulaire avec drag & drop (fait)
6. ✅ Sauvegarde automatique et chargement du layout (fait)
7. 🔄 Intégration avec l'API backend pour données réelles
8. 🔄 WebSocket pour mises à jour en temps réel
9. 🔄 Marqueurs de signaux sur les graphiques
10. 🔄 Gestion des stratégies via l'interface
11. 🔄 Graphiques de performance et PnL
12. 🔄 Support de plusieurs timeframes dynamiques
13. 🔄 Widgets AI (price prediction, anomaly detection, sentiment analysis)

