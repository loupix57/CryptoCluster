# Documentation du Module AI

## Vue d'Ensemble

Documentation complète pour le module AI adapté aux Raspberry Pi 3B+.

## Guides Disponibles

### 1. [Guide des Modèles ML](ML_MODELS_GUIDE.md)
Guide étape par étape pour utiliser les modèles ML :
- Architecture des modèles
- Types de modèles supportés
- Chargement et utilisation
- Pipelines d'inference
- Inference distribuée avec Dispy
- Bonnes pratiques

### 2. [Guide d'Entraînement](TRAINING_GUIDE.md)
Guide complet pour entraîner des modèles légers :
- Collecte de données
- Feature engineering
- Entraînement de modèles
- Optimisation pour Raspberry Pi
- Validation et tests
- Export des modèles

### 3. [Guide de Déploiement](DEPLOYMENT_GUIDE.md)
Guide pour déployer sur Raspberry Pi :
- Transfert des modèles
- Chargement et utilisation
- Inference distribuée
- Optimisation mémoire
- Monitoring et logging
- Intégration avec stratégies

## Architecture

Voir [ARCHITECTURE.md](../ARCHITECTURE.md) pour l'architecture complète du module AI.

## Quick Start

### 1. Entraîner un Modèle (sur PC)

```python
from ai.training.train_price_predictor import train_model

# Entraîner un modèle léger
model = train_model(
    exchange_id='binance',
    symbol='BTC/USDT',
    n_estimators=30,
    max_depth=5
)

# Sauvegarder
model.save('models/price_predictor_light.pkl')
```

### 2. Déployer sur Raspberry Pi

```bash
# Transférer le modèle
scp models/price_predictor_light.pkl pi@node6.lan:/opt/cryptocluster/ai/models/
```

### 3. Utiliser sur Raspberry Pi

```python
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference

# Charger le modèle
model = ModelLoader.load('/opt/cryptocluster/ai/models/price_predictor_light.pkl')

# Créer le pipeline
inference = PriceInference(model)

# Prédire
result = inference.predict(data)
print(f"Prix prédit: ${result['predicted_price']:,.2f}")
```

## Modules Disponibles

### ML (Machine Learning)
- `base_model.py` : Interface abstraite
- `model_loader.py` : Chargement de modèles
- `model_factory.py` : Factory Pattern
- `models/sklearn_model.py` : Modèles scikit-learn
- `models/xgboost_model.py` : Modèles XGBoost
- `inference/` : Pipelines d'inference

### NLP (Natural Language Processing)
- `sentiment_analyzer.py` : Analyse de sentiment (VADER)

### Anomaly Detection
- `statistical_detector.py` : Détection statistique (Z-score, IQR)
- `isolation_forest_detector.py` : Isolation Forest

### RL (Reinforcement Learning)
- `qlearning_agent.py` : Q-Learning simple

## Contraintes Raspberry Pi 3B+

### ✅ Faisable
- Inference avec modèles pré-entraînés légers
- Modèles scikit-learn (< 50 arbres)
- Modèles XGBoost (< 100 arbres, profondeur < 5)
- Détection d'anomalies statistiques
- Analyse de sentiment (VADER)
- Q-Learning simple

### ❌ Pas Faisable
- Entraînement de modèles deep learning
- Modèles complexes avec millions de paramètres
- AutoML complexe
- Traitement de grandes quantités de données en mémoire

## Exemples

Voir `examples/inference_example.py` pour des exemples d'utilisation.

## Support

Pour plus d'informations, voir :
- [ARCHITECTURE.md](../ARCHITECTURE.md) : Architecture complète
- [README.md](../README.md) : Vue d'ensemble du module

