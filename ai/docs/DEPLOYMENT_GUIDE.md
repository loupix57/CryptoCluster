# Guide de Déploiement sur Raspberry Pi

## Vue d'Ensemble

Ce guide explique comment déployer et utiliser les modèles ML sur un cluster de Raspberry Pi 3B+.

## Prérequis

### Installation sur Raspberry Pi

```bash
# Sur chaque Raspberry Pi
sudo apt update
sudo apt install python3-pip python3-numpy python3-pandas

# Installer les dépendances Python
pip3 install scikit-learn xgboost joblib vaderSentiment
```

### Structure des Dossiers

```
/opt/cryptocluster/
├── ai/
│   ├── models/              # Modèles pré-entraînés
│   │   ├── price_predictor_light.pkl
│   │   └── pattern_classifier_light.pkl
│   └── ...
```

## Étape 1 : Transférer les Modèles

### 1.1 Depuis le PC vers Raspberry Pi

```bash
# Depuis le PC (où les modèles ont été entraînés)
scp models/price_predictor_light.pkl pi@node6.lan:/opt/cryptocluster/ai/models/
scp models/price_predictor_light.metadata.pkl pi@node6.lan:/opt/cryptocluster/ai/models/
```

### 1.2 Vérifier la Taille

```bash
# Sur Raspberry Pi
ls -lh /opt/cryptocluster/ai/models/

# Les modèles doivent faire < 10 MB chacun
# Si > 10 MB, ils sont peut-être trop lourds
```

## Étape 2 : Charger un Modèle

### 2.1 Chargement Simple

```python
from ai.ml.model_loader import ModelLoader

# Charger un modèle
model = ModelLoader.load('/opt/cryptocluster/ai/models/price_predictor_light.pkl')

if model is None:
    print("Erreur: Impossible de charger le modèle")
else:
    print(f"✅ Modèle chargé: {model.model_name}")
    print(f"   Type: {model.model_type}")
    print(f"   Chargé: {model.is_model_loaded()}")
```

### 2.2 Chargement avec Métadonnées

```python
# Charger les métadonnées
metadata = ModelLoader.load_metadata('/opt/cryptocluster/ai/models/price_predictor_light.pkl')

if metadata:
    print(f"Features: {metadata.get('feature_names')}")
    print(f"R²: {metadata.get('r2', 'N/A')}")
```

## Étape 3 : Utiliser un Pipeline d'Inference

### 3.1 Prédiction de Prix

```python
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference

# Charger le modèle
model = ModelLoader.load('/opt/cryptocluster/ai/models/price_predictor_light.pkl')

# Créer le pipeline
inference = PriceInference(model)

# Données d'entrée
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

# Prédire
result = inference.predict(data)

if result['success']:
    print(f"Prix actuel: ${result['current_price']:,.2f}")
    print(f"Prix prédit: ${result['predicted_price']:,.2f}")
    print(f"Variation: {result['price_change_pct']:.2f}%")
else:
    print(f"Erreur: {result.get('error')}")
```

### 3.2 Classification de Patterns

```python
from ai.ml.inference.pattern_inference import PatternInference

# Charger le modèle
model = ModelLoader.load('/opt/cryptocluster/ai/models/pattern_classifier_light.pkl')

# Créer le pipeline
inference = PatternInference(model)

# Données d'entrée
data = {
    'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0]
}

# Classifier
result = inference.predict(data)

if result['success']:
    print(f"Pattern: {result['pattern']}")
```

## Étape 4 : Inference Distribuée avec Dispy

### 4.1 Créer un Worker Dispy

```python
# ai/workers/ml_inference_worker.py
"""
Worker Dispy pour inference ML distribuée.
"""

import sys
import os

# Ajouter le chemin du projet
sys.path.insert(0, '/opt/cryptocluster')

def price_inference_worker(model_path, data):
    """
    Worker pour inference de prix distribuée.
    
    Args:
        model_path: Chemin vers le modèle pré-entraîné
        data: Données d'entrée (OHLCV + indicateurs)
    
    Returns:
        Résultat de la prédiction
    """
    try:
        from ai.ml.model_loader import ModelLoader
        from ai.ml.inference.price_inference import PriceInference
        
        # Charger le modèle (une seule fois par worker)
        model = ModelLoader.load(model_path)
        if model is None:
            return {
                'success': False,
                'error': 'Impossible de charger le modèle'
            }
        
        # Créer le pipeline
        inference = PriceInference(model)
        
        # Faire la prédiction
        result = inference.predict(data)
        
        return result
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e)
        }

def pattern_inference_worker(model_path, data):
    """
    Worker pour classification de patterns distribuée.
    """
    try:
        from ai.ml.model_loader import ModelLoader
        from ai.ml.inference.pattern_inference import PatternInference
        
        model = ModelLoader.load(model_path)
        if model is None:
            return {'success': False, 'error': 'Impossible de charger le modèle'}
        
        inference = PatternInference(model)
        result = inference.predict(data)
        
        return result
        
    except Exception as e:
        return {'success': False, 'error': str(e)}
```

### 4.2 Utiliser depuis le Client

```python
# Sur le PC ou nœud orchestrateur
from exchanges.orchestration.dispy_client import DispyExchangeClient
from ai.workers.ml_inference_worker import price_inference_worker

# Créer le client Dispy
client = DispyExchangeClient(
    cluster_nodes=['node6.lan', 'node7.lan', 'node8.lan']
)

# Données à prédire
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

# Chemin du modèle (doit être accessible depuis tous les workers)
model_path = '/opt/cryptocluster/ai/models/price_predictor_light.pkl'

# Distribuer l'inference
job = client.submit_job(price_inference_worker, model_path, data)

# Attendre le résultat
result = job()

if result['success']:
    print(f"Prix prédit: ${result['predicted_price']:,.2f}")
else:
    print(f"Erreur: {result.get('error')}")
```

### 4.3 Inference en Batch Distribuée

```python
def batch_inference_distributed(client, model_path, data_list):
    """
    Fait plusieurs prédictions en distribuant sur le cluster.
    """
    jobs = []
    
    # Soumettre tous les jobs
    for data in data_list:
        job = client.submit_job(price_inference_worker, model_path, data)
        jobs.append(job)
    
    # Collecter les résultats
    results = []
    for job in jobs:
        result = job()
        results.append(result)
    
    return results

# Utilisation
data_list = [
    {'ohlcv': [...], 'indicators': {...}},
    {'ohlcv': [...], 'indicators': {...}},
    # ...
]

results = batch_inference_distributed(client, model_path, data_list)
```

## Étape 5 : Optimisation Mémoire

### 5.1 Charger le Modèle une Seule Fois

```python
# ✅ BON : Charger une seule fois
model = ModelLoader.load(model_path)
inference = PriceInference(model)

# Réutiliser pour plusieurs prédictions
for data in data_list:
    result = inference.predict(data)

# ❌ MAUVAIS : Charger à chaque fois
for data in data_list:
    model = ModelLoader.load(model_path)  # Lourd !
    inference = PriceInference(model)
    result = inference.predict(data)
```

### 5.2 Cache de Modèles

```python
from functools import lru_cache

class ModelCache:
    """
    Cache pour éviter de recharger les modèles.
    """
    def __init__(self):
        self.models = {}
    
    def get_model(self, model_path):
        """
        Récupère un modèle depuis le cache ou le charge.
        """
        if model_path not in self.models:
            model = ModelLoader.load(model_path)
            if model:
                self.models[model_path] = model
        return self.models.get(model_path)

# Utilisation
cache = ModelCache()
model = cache.get_model(model_path)
```

## Étape 6 : Monitoring et Logging

### 6.1 Suivre les Performances

```python
import time
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def monitored_predict(inference, data):
    """
    Prédiction avec monitoring.
    """
    start_time = time.time()
    
    try:
        result = inference.predict(data)
        latency = time.time() - start_time
        
        if result['success']:
            logger.info(f"Prédiction réussie en {latency:.3f}s")
        else:
            logger.warning(f"Prédiction échouée: {result.get('error')}")
        
        return result
        
    except Exception as e:
        latency = time.time() - start_time
        logger.error(f"Erreur après {latency:.3f}s: {e}")
        return {'success': False, 'error': str(e)}
```

### 6.2 Statistiques d'Utilisation

```python
class InferenceStats:
    """
    Statistiques d'inference.
    """
    def __init__(self):
        self.count = 0
        self.success_count = 0
        self.total_latency = 0.0
        self.errors = []
    
    def record(self, success, latency):
        """
        Enregistre une prédiction.
        """
        self.count += 1
        self.total_latency += latency
        if success:
            self.success_count += 1
        else:
            self.errors.append(latency)
    
    def get_stats(self):
        """
        Retourne les statistiques.
        """
        if self.count == 0:
            return {}
        
        return {
            'total': self.count,
            'success': self.success_count,
            'error': self.count - self.success_count,
            'success_rate': self.success_count / self.count,
            'avg_latency': self.total_latency / self.count,
            'error_count': len(self.errors)
        }

# Utilisation
stats = InferenceStats()

for data in data_list:
    start = time.time()
    result = inference.predict(data)
    latency = time.time() - start
    
    stats.record(result['success'], latency)

print(f"Statistiques: {stats.get_stats()}")
```

## Étape 7 : Intégration avec les Stratégies

### 7.1 Enrichir une Stratégie avec ML

```python
from exchanges.strategies.base_strategy import BaseStrategy
from ai.ml.inference.price_inference import PriceInference

class MLEnhancedStrategy(BaseStrategy):
    """
    Stratégie enrichie avec prédictions ML.
    """
    def __init__(self, model_path):
        super().__init__()
        model = ModelLoader.load(model_path)
        self.inference = PriceInference(model)
    
    def generate_signal(self, data):
        """
        Génère un signal en combinant analyse technique et ML.
        """
        # Analyse technique classique
        technical_signal = self._technical_analysis(data)
        
        # Prédiction ML
        ml_result = self.inference.predict(data)
        
        if not ml_result['success']:
            return technical_signal
        
        # Combiner les signaux
        ml_prediction = ml_result['predicted_price']
        current_price = ml_result['current_price']
        
        if ml_prediction > current_price * 1.02:  # +2%
            return 'BUY'
        elif ml_prediction < current_price * 0.98:  # -2%
            return 'SELL'
        else:
            return technical_signal
```

## Résumé

1. **Transférer** les modèles depuis le PC vers Raspberry Pi
2. **Charger** les modèles avec `ModelLoader`
3. **Utiliser** les pipelines d'inference (`PriceInference`, `PatternInference`)
4. **Distribuer** l'inference avec Dispy pour paralléliser
5. **Optimiser** la mémoire (charger une seule fois, cache)
6. **Monitorer** les performances et erreurs
7. **Intégrer** avec les stratégies de trading

## Prochaines Étapes

- Voir `ML_MODELS_GUIDE.md` pour l'utilisation détaillée
- Voir `TRAINING_GUIDE.md` pour l'entraînement
- Voir `EXAMPLES.md` pour plus d'exemples

