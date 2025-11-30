# Idées de Composants Frontend pour le Module AI

Documentation des idées de composants frontend liés au module `ai/` pour visualiser et interagir avec les fonctionnalités d'intelligence artificielle.

## 1. Dashboard de Prédictions ML

**Description** : Affichage des prédictions de prix en temps réel avec visualisations

**Fonctionnalités** :
- Affichage des prédictions de prix en temps réel
- Graphique comparant prix réel vs prédit
- Métriques de précision (MAE, RMSE, etc.)
- Historique des prédictions
- Sélection du modèle (sklearn, XGBoost)
- Visualisation des features utilisées

**Endpoints API nécessaires** :
- `/api/ml/predict` - Faire une prédiction
- `/api/ml/models` - Liste des modèles disponibles
- `/api/ml/performance` - Métriques de performance

**Composants** :
- `PricePredictionChart` - Graphique prix réel vs prédit
- `ModelSelector` - Sélection du modèle
- `PredictionMetrics` - Affichage des métriques
- `FeatureImportance` - Visualisation de l'importance des features

---

## 2. Panneau de Détection d'Anomalies

**Description** : Détecter et visualiser les anomalies dans les données de marché

**Fonctionnalités** :
- Graphique avec anomalies marquées
- Sélection du détecteur (Isolation Forest, Z-score, IQR)
- Alertes visuelles pour les anomalies détectées
- Statistiques sur les anomalies (fréquence, sévérité)
- Historique des anomalies
- Configuration des seuils de détection

**Endpoints API nécessaires** :
- `/api/anomaly/detect` - Détecter des anomalies
- `/api/anomaly/history` - Historique des anomalies
- `/api/anomaly/config` - Configuration des détecteurs

**Composants** :
- `AnomalyChart` - Graphique avec anomalies marquées
- `AnomalyDetectorSelector` - Sélection du détecteur
- `AnomalyStats` - Statistiques sur les anomalies
- `AnomalyAlerts` - Alertes visuelles

---

## 3. Analyseur de Sentiment

**Description** : Analyser le sentiment des news, tweets et autres textes

**Fonctionnalités** :
- Analyse de sentiment en temps réel
- Input pour analyser du texte (news, tweets, etc.)
- Graphique d'évolution du sentiment dans le temps
- Scores détaillés (positif, neutre, négatif, compound)
- Corrélation sentiment vs prix
- Liste des dernières analyses

**Endpoints API nécessaires** :
- `/api/nlp/sentiment` - Analyser un texte
- `/api/nlp/sentiment/history` - Historique des analyses
- `/api/nlp/sentiment/correlation` - Corrélation avec prix

**Composants** :
- `SentimentInput` - Zone de saisie pour analyser du texte
- `SentimentChart` - Graphique d'évolution du sentiment
- `SentimentScores` - Affichage des scores détaillés
- `SentimentCorrelation` - Graphique de corrélation avec prix

---

## 4. Visualiseur d'Agent RL

**Description** : Visualiser l'état et l'apprentissage de l'agent de reinforcement learning

**Fonctionnalités** :
- État actuel de l'agent Q-Learning
- Table Q visualisée (heatmap)
- Actions sélectionnées dans le temps
- Récompenses reçues
- Graphique d'apprentissage (évolution des Q-values)
- Configuration des hyperparamètres (learning rate, epsilon, etc.)

**Endpoints API nécessaires** :
- `/api/rl/agent/state` - État actuel de l'agent
- `/api/rl/agent/q-table` - Table Q
- `/api/rl/agent/history` - Historique des actions/récompenses
- `/api/rl/agent/config` - Configuration de l'agent

**Composants** :
- `QTableHeatmap` - Visualisation de la table Q
- `RLAgentState` - État actuel de l'agent
- `RLActionsChart` - Graphique des actions dans le temps
- `RLRewardsChart` - Graphique des récompenses
- `RLConfigPanel` - Configuration des hyperparamètres

---

## 5. Gestionnaire de Modèles ML

**Description** : Gérer les modèles ML disponibles et leurs performances

**Fonctionnalités** :
- Liste des modèles disponibles (chargés/pré-entraînés)
- Métriques de performance par modèle
- Comparaison de modèles côte à côte
- Chargement/déchargement de modèles
- Informations sur les modèles (type, features, taille)
- Historique des prédictions par modèle

**Endpoints API nécessaires** :
- `/api/ml/models` - Liste des modèles
- `/api/ml/models/{id}` - Détails d'un modèle
- `/api/ml/models/{id}/performance` - Performance d'un modèle
- `/api/ml/models/{id}/load` - Charger un modèle
- `/api/ml/models/{id}/unload` - Décharger un modèle

**Composants** :
- `ModelList` - Liste des modèles
- `ModelCard` - Carte d'affichage d'un modèle
- `ModelComparison` - Comparaison de modèles
- `ModelPerformance` - Métriques de performance

---

## 6. Feature Engineering Dashboard

**Description** : Visualiser et gérer les features extraites pour les modèles ML

**Fonctionnalités** :
- Visualisation des features extraites
- Importance des features (feature importance)
- Graphiques de distribution des features
- Sélection manuelle de features
- Export/import de configurations de features

**Endpoints API nécessaires** :
- `/api/ml/features` - Liste des features
- `/api/ml/features/importance` - Importance des features
- `/api/ml/features/distribution` - Distribution des features
- `/api/ml/features/config` - Configuration des features

**Composants** :
- `FeatureList` - Liste des features
- `FeatureImportanceChart` - Graphique d'importance
- `FeatureDistributionChart` - Distribution des features
- `FeatureSelector` - Sélection de features

---

## 7. Backtesting Visuel

**Description** : Interface pour lancer des backtests et visualiser les résultats

**Fonctionnalités** :
- Interface pour lancer des backtests
- Graphiques de performance (equity curve)
- Métriques de backtest (Sharpe ratio, max drawdown, etc.)
- Comparaison de plusieurs backtests
- Export des résultats

**Endpoints API nécessaires** :
- `/api/backtest/run` - Lancer un backtest
- `/api/backtest/{id}` - Résultats d'un backtest
- `/api/backtest/{id}/metrics` - Métriques d'un backtest
- `/api/backtest/history` - Historique des backtests

**Composants** :
- `BacktestRunner` - Interface pour lancer un backtest
- `EquityCurveChart` - Graphique de l'equity curve
- `BacktestMetrics` - Métriques de backtest
- `BacktestComparison` - Comparaison de backtests

---

## 8. Monitoring des Performances AI

**Description** : Surveiller les performances des systèmes AI en temps réel

**Fonctionnalités** :
- Métriques en temps réel (latence, précision, etc.)
- Graphiques de performance dans le temps
- Alertes si performance dégrade
- Statistiques d'utilisation (nombre de prédictions, etc.)

**Endpoints API nécessaires** :
- `/api/ai/monitoring/metrics` - Métriques en temps réel
- `/api/ai/monitoring/history` - Historique des métriques
- `/api/ai/monitoring/alerts` - Alertes de performance

**Composants** :
- `AIMetricsDashboard` - Dashboard de métriques
- `PerformanceChart` - Graphique de performance
- `AIMonitoringAlerts` - Alertes de performance
- `UsageStats` - Statistiques d'utilisation

---

## Priorités Suggérées

1. **Dashboard de Prédictions ML** - Très utile et impactant
2. **Panneau de Détection d'Anomalies** - Complémentaire aux indicateurs
3. **Analyseur de Sentiment** - Simple et visuel
4. **Visualiseur d'Agent RL** - Intéressant pour comprendre l'apprentissage

---

## Notes d'Implémentation

- Tous les composants doivent être compatibles avec le système de Dashboard
- Utiliser ECharts pour les graphiques (cohérence avec le reste)
- Données mockées avec fallback automatique si API indisponible
- Architecture modulaire avec hooks personnalisés
- Menus interactifs intégrés comme pour les autres composants

