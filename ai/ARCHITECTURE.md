# Architecture du Module AI - Intelligence Artificielle

## Vue d'Ensemble

Le module `ai` intègre différentes techniques d'intelligence artificielle **adaptées aux contraintes d'un cluster de Raspberry Pi 3B+**.

### ⚠️ Contraintes du Raspberry Pi 3B+

- **CPU** : ARM Cortex-A53 quad-core à 1.4 GHz (limité)
- **RAM** : 1 GB (très limité pour le ML lourd)
- **Pas de GPU** : Pas d'accélération matérielle
- **Stockage** : SD card (lent pour I/O intensif)

### ✅ Ce qui est FAISABLE

1. **Inference (prédiction)** avec modèles pré-entraînés légers
2. **Feature Engineering** distribué (calculs simples)
3. **Modèles légers** : scikit-learn, XGBoost (petits datasets)
4. **Analyse statistique** : indicateurs techniques, corrélations
5. **Détection d'anomalies** : méthodes statistiques (Isolation Forest, Z-score)
6. **Analyse de sentiment** : modèles légers (VADER, TextBlob)
7. **Reinforcement Learning** : agents simples avec Q-Learning (pas Deep Q-Network)

### ❌ Ce qui n'est PAS faisable

1. **Entraînement de modèles deep learning** (LSTM, Transformer) - trop lourd
2. **Modèles complexes** avec millions de paramètres
3. **AutoML complexe** (recherche d'architecture neuronale)
4. **Traitement de grandes quantités de données** en mémoire

### 🎯 Architecture Adaptée

**Principe** : **Training sur machine puissante** (PC/cloud) → **Inference distribuée sur Raspberry Pi**

## Structure des Dossiers

```
ai/
├── ml/                        # Machine Learning (légers)
│   ├── __init__.py
│   ├── base_model.py          # Interface abstraite pour modèles ML
│   ├── model_loader.py        # Chargement de modèles pré-entraînés
│   ├── model_factory.py       # Factory Pattern pour créer des modèles
│   ├── models/                # Modèles ML légers
│   │   ├── __init__.py
│   │   ├── sklearn_model.py   # Modèles scikit-learn (légers)
│   │   ├── xgboost_model.py   # XGBoost (modèles petits)
│   │   └── ensemble_model.py  # Ensemble de modèles légers
│   ├── inference/             # Inference distribuée (Template Method)
│   │   ├── __init__.py
│   │   ├── base_inference.py  # Pipeline d'inference de base
│   │   ├── price_inference.py # Prédiction de prix
│   │   └── pattern_inference.py  # Classification de patterns
│   └── features/              # Feature Engineering distribué
│       ├── __init__.py
│       ├── feature_extractor.py  # Extraction de features
│       └── feature_selector.py    # Sélection de features
│
├── nlp/                       # Natural Language Processing (légers)
│   ├── __init__.py
│   ├── base_analyzer.py       # Interface abstraite
│   ├── sentiment_analyzer.py  # Analyse de sentiment (VADER, TextBlob)
│   ├── news_analyzer.py       # Analyse de news (légers)
│   └── text_preprocessor.py  # Préprocessing de texte
│
├── anomaly/                   # Détection d'Anomalies (statistiques)
│   ├── __init__.py
│   ├── base_detector.py       # Interface abstraite
│   ├── statistical_detector.py  # Détection statistique (Z-score, IQR)
│   ├── isolation_forest_detector.py  # Isolation Forest (léger)
│   └── moving_average_detector.py  # Détection avec moyennes mobiles
│
├── rl/                        # Reinforcement Learning (simples)
│   ├── __init__.py
│   ├── base_agent.py          # Interface abstraite pour agents RL
│   ├── trading_environment.py  # Environnement de trading pour RL
│   ├── qlearning_agent.py     # Q-Learning simple (pas Deep Q-Network)
│   └── reward_functions.py   # Fonctions de récompense
│
├── training/                  # Training (sur machine puissante)
│   ├── __init__.py
│   ├── model_trainer.py       # Entraînement de modèles
│   ├── model_exporter.py     # Export de modèles pour Raspberry Pi
│   └── hyperparameter_tuning.py  # Optimisation hyperparamètres
│
├── utils/                     # Utilitaires
│   ├── __init__.py
│   ├── data_loader.py         # Chargement de données
│   ├── metrics.py             # Métriques d'évaluation
│   └── model_optimizer.py    # Optimisation de modèles pour Raspberry Pi
│
└── examples/                  # Exemples d'utilisation
    ├── __init__.py
    ├── inference_example.py   # Exemple d'inference distribuée
    └── training_example.py    # Exemple d'entraînement (sur PC)
```

## Design Patterns Utilisés

### 1. Adapter Pattern
- **Objectif** : Adapter différents frameworks ML légers (scikit-learn, XGBoost) à une interface commune
- **Implémentation** : `ml/models/` avec des adapters pour chaque framework
- **Avantage** : Permet de changer de framework sans modifier le code métier

### 2. Template Method Pattern
- **Objectif** : Définir le squelette des pipelines d'inference
- **Implémentation** : `ml/inference/base_inference.py` avec sous-classes concrètes
- **Avantage** : Réutilisabilité et cohérence des pipelines

### 3. Strategy Pattern
- **Objectif** : Interchanger différentes approches ML légères
- **Implémentation** : `ml/base_model.py` avec différentes implémentations
- **Avantage** : Flexibilité dans le choix des algorithmes

### 4. Factory Pattern
- **Objectif** : Créer des instances de modèles ML de manière centralisée
- **Implémentation** : `ml/model_factory.py`
- **Avantage** : Découplage de la création d'objets

### 5. Decorator Pattern
- **Objectif** : Ajouter des fonctionnalités aux modèles (normalisation, validation, logging)
- **Implémentation** : Décorateurs pour enrichir les modèles
- **Avantage** : Extension de fonctionnalités sans modifier le code existant

## Architecture Distribuée

### Workflow Recommandé

```
1. TRAINING (sur PC/Cloud puissant)
   ├── Collecte de données historiques
   ├── Feature engineering
   ├── Entraînement de modèles légers
   └── Export de modèles optimisés

2. DEPLOYMENT (sur Raspberry Pi)
   ├── Chargement de modèles pré-entraînés
   ├── Feature engineering distribué
   ├── Inference distribuée
   └── Agrégation des résultats
```

### Distribution des Tâches

- **Feature Engineering** : Distribué sur les Raspberry Pi (calculs simples)
- **Inference** : Distribuée sur les Raspberry Pi (modèles légers)
- **Training** : Sur machine puissante (PC/cloud)
- **Agrégation** : Sur le nœud principal

## Modèles Recommandés pour Raspberry Pi 3B+

### Machine Learning

1. **scikit-learn** :
   - Random Forest (petits arbres)
   - SVM (linéaire)
   - Logistic Regression
   - K-Means (clustering)

2. **XGBoost** :
   - Modèles avec peu d'arbres (< 100)
   - Profondeur limitée (< 5)

3. **Modèles pré-entraînés** :
   - Modèles exportés depuis PC/cloud
   - Format : pickle, joblib, ONNX (optimisé)

### NLP

1. **VADER** : Analyse de sentiment (léger, pas d'entraînement)
2. **TextBlob** : Analyse de sentiment simple
3. **NLTK** : Préprocessing de texte (léger)

### Détection d'Anomalies

1. **Isolation Forest** : Léger, efficace
2. **Z-score** : Méthode statistique simple
3. **IQR (Interquartile Range)** : Méthode statistique simple

### Reinforcement Learning

1. **Q-Learning** : Table de Q-values (pas de réseau de neurones)
2. **SARSA** : Similaire à Q-Learning
3. **Pas de Deep Q-Network** : Trop lourd pour Raspberry Pi 3B+

## Optimisations pour Raspberry Pi

### 1. Réduction de la Complexité des Modèles

- Limiter le nombre de features
- Utiliser des modèles simples
- Quantification des modèles (réduction de précision)

### 2. Optimisation Mémoire

- Charger les modèles une seule fois
- Utiliser des générateurs pour les données
- Libérer la mémoire après chaque inference

### 3. Distribution des Calculs

- Feature engineering distribué
- Inference parallèle sur plusieurs Raspberry Pi
- Agrégation des résultats

### 4. Utilisation de Dispy

- Distribution des tâches d'inference
- Parallélisation des calculs
- Gestion de la charge

## Intégration avec le Module Exchanges

Le module `ai` s'intègre avec `exchanges` de plusieurs façons :

1. **Données** : Utilise les données collectées par `exchanges/workers/`
2. **Stratégies** : Enrichit les stratégies de `exchanges/strategies/` avec des prédictions ML
3. **Trading** : Fournit des signaux pour `exchanges/trading/`
4. **Analysis** : Complète `exchanges/analysis/` avec de l'analyse prédictive

## Technologies et Bibliothèques

### Pour Raspberry Pi (légers)

- **scikit-learn** : Machine Learning classique (léger)
- **XGBoost** : Gradient Boosting (modèles petits)
- **NLTK / TextBlob** : NLP léger
- **VADER** : Analyse de sentiment (pas d'entraînement)
- **NumPy / Pandas** : Calculs numériques
- **joblib** : Sauvegarde/chargement de modèles

### Pour Training (PC/Cloud)

- **TensorFlow / Keras** : Deep Learning (si nécessaire)
- **PyTorch** : Deep Learning (alternative)
- **Optuna / Hyperopt** : Optimisation d'hyperparamètres
- **ONNX** : Export de modèles optimisés

## Exemple d'Utilisation

```python
# Sur Raspberry Pi : Inference distribuée
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference

# Charger un modèle pré-entraîné (léger)
model = ModelLoader.load('price_predictor_light.pkl')

# Créer un pipeline d'inference
inference = PriceInference(model)

# Faire une prédiction
prediction = inference.predict(features)

# Sur PC : Training
from ai.training.model_trainer import ModelTrainer

# Entraîner un modèle léger
trainer = ModelTrainer()
model = trainer.train_light_model(data, target='price')
trainer.export_model(model, 'price_predictor_light.pkl')
```
