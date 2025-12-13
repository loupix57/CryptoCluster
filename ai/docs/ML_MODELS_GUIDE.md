# Guide Complet des Modèles ML - Étape par Étape

## Vue d'Ensemble

Ce guide explique comment utiliser les modèles ML adaptés aux Raspberry Pi 3B+ dans le module `ai`.

## Architecture des Modèles

### Principe : Training sur PC/Cloud → Inference sur Raspberry Pi

```
┌─────────────────────────────────┐
│  TRAINING (PC/Cloud puissant)   │
│  - Collecte de données          │
│  - Feature engineering          │
│  - Entraînement de modèles      │
│  - Export de modèles légers     │
└──────────────┬──────────────────┘
               │
               ↓ Export (.pkl, .joblib)
               │
┌──────────────┴──────────────────┐
│  DEPLOYMENT (Raspberry Pi)       │
│  - Chargement de modèles         │
│  - Feature engineering distribué │
│  - Inference distribuée          │
│  - Agrégation des résultats      │
└──────────────────────────────────┘
```

## Types de Modèles Supportés

### 1. scikit-learn (SklearnModel)

**Caractéristiques** :
- ✅ Très léger en mémoire
- ✅ Rapide pour l'inference
- ✅ Pas de GPU nécessaire
- ✅ Parfait pour Raspberry Pi 3B+

**Modèles recommandés** :
- `RandomForestRegressor` : Prédiction de prix (petits arbres < 50)
- `RandomForestClassifier` : Classification de patterns (< 50 arbres)
- `SVM` (linéaire) : Classification simple
- `LogisticRegression` : Classification binaire
- `KMeans` : Clustering

**Limites** :
- ❌ Pas de modèles deep learning
- ❌ Modèles complexes avec beaucoup de paramètres

### 2. XGBoost (XGBoostModel)

**Caractéristiques** :
- ✅ Performant avec peu d'arbres
- ✅ Léger si bien configuré
- ✅ Bon pour les données tabulaires

**Modèles recommandés** :
- `XGBRegressor` : Prédiction de prix (n_estimators < 100, max_depth < 5)
- `XGBClassifier` : Classification (n_estimators < 100, max_depth < 5)

**Limites** :
- ⚠️ Peut être lourd si trop d'arbres
- ⚠️ Nécessite optimisation pour Raspberry Pi

## Étape 1 : Entraînement sur PC/Cloud

### 1.1 Préparer les Données

```python
from ai.utils.data_loader import DataLoader
import pandas as pd

# Charger les données depuis InfluxDB
data = DataLoader.load_from_influxdb(
    exchange_id='binance',
    symbol='BTC/USDT',
    timeframe='1m',
    limit=10000
)

# Ou depuis un fichier CSV
# data = DataLoader.load_from_influxdb(...)  # Charger depuis InfluxDB
```

### 1.2 Feature Engineering

```python
import pandas as pd
import numpy as np

def create_features(df):
    """
    Crée des features depuis les données OHLCV.
    """
    features = pd.DataFrame()
    
    # Features de base
    features['open'] = df['open']
    features['high'] = df['high']
    features['low'] = df['low']
    features['close'] = df['close']
    features['volume'] = df['volume']
    
    # Features calculées
    features['body_size'] = abs(df['close'] - df['open'])
    features['upper_shadow'] = df['high'] - df[['open', 'close']].max(axis=1)
    features['lower_shadow'] = df[['open', 'close']].min(axis=1) - df['low']
    features['total_range'] = df['high'] - df['low']
    
    # Ratios
    features['body_ratio'] = features['body_size'] / features['total_range']
    features['upper_shadow_ratio'] = features['upper_shadow'] / features['total_range']
    features['lower_shadow_ratio'] = features['lower_shadow'] / features['total_range']
    
    # Indicateurs techniques
    features['rsi'] = calculate_rsi(df['close'], period=14)
    features['sma_20'] = df['close'].rolling(20).mean()
    features['sma_50'] = df['close'].rolling(50).mean()
    
    # MACD
    macd, signal, histogram = calculate_macd(df['close'])
    features['macd'] = macd
    features['macd_signal'] = signal
    features['macd_histogram'] = histogram
    
    # Bollinger Bands
    bb_upper, bb_lower = calculate_bollinger_bands(df['close'], period=20)
    features['bb_upper'] = bb_upper
    features['bb_lower'] = bb_lower
    
    return features

# Créer les features
X = create_features(data)
y = data['close'].shift(-1)  # Prix futur (target)

# Supprimer les NaN
valid_idx = ~(X.isna().any(axis=1) | y.isna())
X = X[valid_idx]
y = y[valid_idx]
```

### 1.3 Entraîner un Modèle Léger

#### Exemple avec scikit-learn

```python
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
import joblib
import pickle

# Diviser les données
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, random_state=42
)

# Créer un modèle léger (adapté pour Raspberry Pi)
model = RandomForestRegressor(
    n_estimators=30,      # Peu d'arbres pour être léger
    max_depth=5,          # Profondeur limitée
    min_samples_split=10,
    random_state=42,
    n_jobs=-1
)

# Entraîner
model.fit(X_train, y_train)

# Évaluer
score = model.score(X_test, y_test)
print(f"Score R²: {score:.4f}")

# Sauvegarder le modèle
joblib.dump(model, 'models/price_predictor_light.pkl')

# Sauvegarder les métadonnées
metadata = {
    'feature_names': list(X.columns),
    'model_type': 'sklearn',
    'model_class': 'RandomForestRegressor',
    'score': float(score),
    'n_features': len(X.columns),
    'n_samples': len(X_train)
}

with open('models/price_predictor_light.metadata.pkl', 'wb') as f:
    pickle.dump(metadata, f)
```

#### Exemple avec XGBoost

```python
import xgboost as xgb

# Créer un modèle XGBoost léger
model = xgb.XGBRegressor(
    n_estimators=50,      # Peu d'arbres
    max_depth=4,          # Profondeur limitée
    learning_rate=0.1,
    random_state=42,
    n_jobs=-1
)

# Entraîner
model.fit(X_train, y_train)

# Évaluer
score = model.score(X_test, y_test)
print(f"Score R²: {score:.4f}")

# Sauvegarder
joblib.dump(model, 'models/price_predictor_xgb_light.pkl')
```

### 1.4 Optimiser pour Raspberry Pi

```python
def optimize_model_for_raspberry_pi(model, X_train, y_train):
    """
    Optimise un modèle pour être léger sur Raspberry Pi.
    """
    # Réduire le nombre d'arbres
    if hasattr(model, 'n_estimators'):
        model.n_estimators = min(model.n_estimators, 50)
    
    # Réduire la profondeur
    if hasattr(model, 'max_depth'):
        model.max_depth = min(model.max_depth, 5)
    
    # Réentraîner avec les paramètres optimisés
    model.fit(X_train, y_train)
    
    return model
```

## Étape 2 : Déploiement sur Raspberry Pi

### 2.1 Transférer les Modèles

```bash
# Depuis le PC, transférer les modèles vers Raspberry Pi
scp models/price_predictor_light.pkl pi@node6.lan:/opt/cryptocluster/ai/models/
scp models/price_predictor_light.metadata.pkl pi@node6.lan:/opt/cryptocluster/ai/models/
```

### 2.2 Charger un Modèle

```python
from ai.ml.model_loader import ModelLoader

# Charger un modèle pré-entraîné
model = ModelLoader.load('models/price_predictor_light.pkl')

if model is None:
    print("Erreur: Impossible de charger le modèle")
else:
    print(f"Modèle chargé: {model.model_name}")
    print(f"Type: {model.model_type}")
    print(f"Chargé: {model.is_model_loaded()}")
```

### 2.3 Utiliser un Pipeline d'Inference

#### Prédiction de Prix

```python
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference

# Charger le modèle
model = ModelLoader.load('models/price_predictor_light.pkl')

# Créer un pipeline d'inference
inference = PriceInference(model)

# Données d'entrée (OHLCV + indicateurs)
data = {
    'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0],
    'indicators': {
        'rsi': 55.0,
        'macd': [100.0, 50.0, 50.0],
        'sma_20': 50000.0,
        'sma_50': 49000.0,
        'bb_upper': 51000.0,
        'bb_lower': 49000.0
    }
}

# Faire une prédiction
result = inference.predict(data)

if result['success']:
    print(f"Prix actuel: {result['current_price']}")
    print(f"Prix prédit: {result['predicted_price']}")
    print(f"Variation: {result['price_change_pct']:.2f}%")
```

#### Classification de Patterns

```python
from ai.ml.inference.pattern_inference import PatternInference

# Charger le modèle de classification
model = ModelLoader.load('models/pattern_classifier_light.pkl')

# Créer un pipeline d'inference
inference = PatternInference(model)

# Données d'entrée (OHLCV)
data = {
    'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0]
}

# Faire une prédiction
result = inference.predict(data)

if result['success']:
    print(f"Pattern détecté: {result['pattern']}")
```

## Étape 3 : Inference Distribuée avec Dispy

### 3.1 Créer un Worker Dispy

```python
# ai/workers/ml_inference_worker.py
def price_inference_worker(model_path, data):
    """
    Worker Dispy pour inference de prix distribuée.
    """
    from ai.ml.model_loader import ModelLoader
    from ai.ml.inference.price_inference import PriceInference
    
    # Charger le modèle (une seule fois par worker)
    model = ModelLoader.load(model_path)
    if model is None:
        return {'success': False, 'error': 'Impossible de charger le modèle'}
    
    # Créer le pipeline
    inference = PriceInference(model)
    
    # Faire la prédiction
    result = inference.predict(data)
    
    return result
```

### 3.2 Utiliser depuis le Client Dispy

```python
from exchanges.orchestration.dispy_client import DispyExchangeClient
from ai.workers.ml_inference_worker import price_inference_worker

# Créer le client Dispy
client = DispyExchangeClient(cluster_nodes=['node6.lan', 'node7.lan'])

# Données à prédire
data = {
    'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0],
    'indicators': {...}
}

# Distribuer l'inference
model_path = 'models/price_predictor_light.pkl'
job = client.submit_job(price_inference_worker, model_path, data)

# Attendre le résultat
result = job()
print(f"Résultat: {result}")
```

## Étape 4 : Bonnes Pratiques

### 4.1 Optimisation Mémoire

```python
# ✅ BON : Charger le modèle une seule fois
model = ModelLoader.load('models/price_predictor_light.pkl')
inference = PriceInference(model)

# Faire plusieurs prédictions avec le même modèle
for data in data_list:
    result = inference.predict(data)

# ❌ MAUVAIS : Charger le modèle à chaque fois
for data in data_list:
    model = ModelLoader.load('models/price_predictor_light.pkl')  # Lourd !
    inference = PriceInference(model)
    result = inference.predict(data)
```

### 4.2 Gestion des Erreurs

```python
def safe_predict(inference, data):
    """
    Prédiction sécurisée avec gestion d'erreurs.
    """
    try:
        result = inference.predict(data)
        if result['success']:
            return result
        else:
            logger.warning(f"Prédiction échouée: {result.get('error')}")
            return None
    except Exception as e:
        logger.error(f"Erreur lors de la prédiction: {e}")
        return None
```

### 4.3 Validation des Features

```python
def validate_features(features, expected_count):
    """
    Valide que les features sont correctes.
    """
    if len(features) != expected_count:
        raise ValueError(f"Nombre de features incorrect: {len(features)} != {expected_count}")
    
    import math
    for i, feature in enumerate(features):
        if math.isnan(feature) or math.isinf(feature):
            raise ValueError(f"Feature {i} invalide: {feature}")
    
    return True
```

## Étape 5 : Monitoring et Évaluation

### 5.1 Suivre les Performances

```python
import time
from collections import deque

class InferenceMonitor:
    """
    Monitor pour suivre les performances de l'inference.
    """
    def __init__(self, max_history=100):
        self.latencies = deque(maxlen=max_history)
        self.errors = deque(maxlen=max_history)
    
    def record(self, latency, success):
        """
        Enregistre une prédiction.
        """
        self.latencies.append(latency)
        if not success:
            self.errors.append(time.time())
    
    def get_stats(self):
        """
        Retourne les statistiques.
        """
        if not self.latencies:
            return {}
        
        import statistics
        return {
            'avg_latency': statistics.mean(self.latencies),
            'min_latency': min(self.latencies),
            'max_latency': max(self.latencies),
            'error_rate': len(self.errors) / len(self.latencies) if self.latencies else 0
        }

# Utilisation
monitor = InferenceMonitor()

start = time.time()
result = inference.predict(data)
latency = time.time() - start

monitor.record(latency, result['success'])
stats = monitor.get_stats()
print(f"Latence moyenne: {stats['avg_latency']:.3f}s")
```

## Résumé

1. **Training** : Sur PC/Cloud avec modèles légers (peu d'arbres, profondeur limitée)
2. **Export** : Sauvegarder en `.pkl` ou `.joblib` avec métadonnées
3. **Déploiement** : Transférer vers Raspberry Pi
4. **Inference** : Utiliser les pipelines d'inference pour prédire
5. **Distribution** : Utiliser Dispy pour distribuer l'inference
6. **Monitoring** : Suivre les performances et erreurs

## Prochaines Étapes

- Voir `TRAINING_GUIDE.md` pour l'entraînement détaillé
- Voir `DEPLOYMENT_GUIDE.md` pour le déploiement
- Voir `EXAMPLES.md` pour plus d'exemples

