# Module AI - Intelligence Artificielle

## Vue d'Ensemble

Le module `ai` intègre différentes techniques d'intelligence artificielle **adaptées aux contraintes d'un cluster de Raspberry Pi 3B+**.

## ⚠️ Contraintes et Limitations

### Raspberry Pi 3B+ Spécifications

- **CPU** : ARM Cortex-A53 quad-core à 1.4 GHz
- **RAM** : 1 GB (très limité)
- **Pas de GPU** : Pas d'accélération matérielle
- **Stockage** : SD card (lent)

### Ce qui est FAISABLE ✅

1. **Inference (prédiction)** avec modèles pré-entraînés légers
2. **Feature Engineering** distribué (calculs simples)
3. **Modèles légers** : scikit-learn, XGBoost (petits datasets)
4. **Analyse statistique** : indicateurs techniques, corrélations
5. **Détection d'anomalies** : méthodes statistiques
6. **Analyse de sentiment** : modèles légers (VADER, TextBlob)
7. **Reinforcement Learning** : agents simples (Q-Learning)

### Ce qui n'est PAS faisable ❌

1. **Entraînement de modèles deep learning** (LSTM, Transformer)
2. **Modèles complexes** avec millions de paramètres
3. **AutoML complexe**
4. **Traitement de grandes quantités de données** en mémoire

## Architecture

### Principe : Training sur PC/Cloud → Inference sur Raspberry Pi

```
TRAINING (PC/Cloud)
    ↓
Export de modèles légers
    ↓
DEPLOYMENT (Raspberry Pi)
    ↓
Inference distribuée
```

## Structure

```
ai/
├── ml/              # Machine Learning (légers)
├── nlp/             # Natural Language Processing (légers)
├── anomaly/         # Détection d'Anomalies (statistiques)
├── rl/              # Reinforcement Learning (simples)
├── training/        # Training (sur PC/Cloud)
└── utils/           # Utilitaires
```

## Utilisation

### Inference sur Raspberry Pi

```python
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference

# Charger un modèle pré-entraîné
model = ModelLoader.load('price_predictor_light.pkl')

# Créer un pipeline d'inference
inference = PriceInference(model)

# Faire une prédiction
prediction = inference.predict(features)
```

### Training sur PC/Cloud

```python
from ai.training.model_trainer import ModelTrainer

# Entraîner un modèle léger
trainer = ModelTrainer()
model = trainer.train_light_model(data, target='price')
trainer.export_model(model, 'price_predictor_light.pkl')
```

## Modèles Recommandés

- **scikit-learn** : Random Forest, SVM, Logistic Regression
- **XGBoost** : Modèles avec peu d'arbres (< 100)
- **VADER** : Analyse de sentiment (pas d'entraînement)
- **Isolation Forest** : Détection d'anomalies

## Documentation

### Guides Complets

- **[Guide des Modèles ML](docs/ML_MODELS_GUIDE.md)** : Utilisation étape par étape des modèles
- **[Guide d'Entraînement](docs/TRAINING_GUIDE.md)** : Entraîner des modèles légers sur PC/Cloud
- **[Guide de Déploiement](docs/DEPLOYMENT_GUIDE.md)** : Déployer sur Raspberry Pi
- **[Exemples Pratiques](docs/EXAMPLES.md)** : Exemples d'utilisation

### Architecture

Voir `ARCHITECTURE.md` pour l'architecture complète du module.

