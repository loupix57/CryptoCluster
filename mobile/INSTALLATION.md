# Instructions d'installation

## Prérequis

- Node.js (version 18 ou supérieure)
- npm ou yarn
- Expo CLI (installé globalement ou via npx)

## Installation des dépendances

1. Naviguer dans le dossier mobile :

```bash
cd mobile
```

2. Installer les dépendances :

```bash
npm install
```

ou avec yarn :

```bash
yarn install
```

## Démarrage de l'application

1. Démarrer le serveur Expo :

```bash
npm start
```

ou

```bash
expo start
```

2. Options disponibles :
   - Appuyer sur `a` pour ouvrir sur Android
   - Appuyer sur `i` pour ouvrir sur iOS
   - Scanner le QR code avec l'application Expo Go sur votre téléphone

## Dépendances principales

- `expo` : Framework Expo pour React Native
- `react-native-svg` : Bibliothèque pour les graphiques SVG
- `react-native-safe-area-context` : Gestion des zones sûres sur mobile

## Structure des composants

- `src/components/CandlestickChart/` : Graphique de chandelles
- `src/components/IndicatorsPanel/` : Panneau d'indicateurs techniques
- `src/lib/mockData.ts` : Génération de données mockées

## Notes de développement

Les données sont actuellement mockées. Pour connecter à l'API réelle :

1. Créer un service API dans `src/services/api.ts`
2. Modifier les hooks dans `useCandlestickData.ts` pour appeler l'API
3. Ajouter la gestion des états de chargement et d'erreur

