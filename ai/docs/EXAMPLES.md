# Exemples Pratiques - Module AI

## Exemples d'Utilisation des Modèles ML

### Exemple 1 : Prédiction de Prix Simple

```python
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference

# Charger le modèle
model = ModelLoader.load('models/price_predictor_light.pkl')

# Créer le pipeline
inference = PriceInference(model)

# Données d'exemple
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
    print(f"Variation prévue: {result['price_change_pct']:.2f}%")
```

### Exemple 2 : Classification de Patterns

```python
from ai.ml.inference.pattern_inference import PatternInference

model = ModelLoader.load('models/pattern_classifier_light.pkl')
inference = PatternInference(model)

# Bougie d'exemple
data = {
    'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0]
}

result = inference.predict(data)

if result['success']:
    print(f"Pattern détecté: {result['pattern']}")
    # Résultat: 'bullish', 'bearish', ou 'neutral'
```

### Exemple 3 : Inference en Batch

```python
# Faire plusieurs prédictions en une fois
data_list = [
    {'ohlcv': [...], 'indicators': {...}},
    {'ohlcv': [...], 'indicators': {...}},
    {'ohlcv': [...], 'indicators': {...}},
]

results = []
for data in data_list:
    result = inference.predict(data)
    results.append(result)

# Analyser les résultats
predictions = [r['predicted_price'] for r in results if r['success']]
avg_prediction = sum(predictions) / len(predictions)
print(f"Prédiction moyenne: ${avg_prediction:,.2f}")
```

### Exemple 4 : Inference Distribuée avec Dispy

```python
from exchanges.orchestration.dispy_client import DispyExchangeClient
from ai.workers.ml_inference_worker import price_inference_worker

# Créer le client
client = DispyExchangeClient(cluster_nodes=['node6.lan', 'node7.lan', 'node8.lan'])

# Données à prédire
data = {
    'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0],
    'indicators': {...}
}

# Distribuer
model_path = '/opt/cryptocluster/ai/models/price_predictor_light.pkl'
job = client.submit_job(price_inference_worker, model_path, data)

# Attendre le résultat
result = job()
print(f"Résultat: {result}")
```

### Exemple 5 : Analyse de Sentiment

```python
from ai.nlp.sentiment_analyzer import SentimentAnalyzer

# Initialiser
analyzer = SentimentAnalyzer()
analyzer.initialize()

# Analyser un texte
text = "Bitcoin is going to the moon! 🚀"
result = analyzer.analyze(text)

print(f"Sentiment: {result['sentiment']}")
print(f"Score: {result['compound']:.2f}")
```

### Exemple 6 : Détection d'Anomalies

```python
from ai.anomaly.statistical_detector import StatisticalDetector

# Initialiser
detector = StatisticalDetector()
detector.initialize()

# Détecter une anomalie
value = 60000.0  # Prix suspect
result = detector.detect(value)

if result['is_anomaly']:
    print(f"⚠️  Anomalie détectée!")
    print(f"   Z-score: {result['z_score']:.2f}")
    print(f"   Valeur: {result['value']}")
else:
    print("✅ Valeur normale")
```

### Exemple 7 : Intégration avec Stratégie de Trading

```python
from exchanges.strategies.base_strategy import BaseStrategy
from ai.ml.inference.price_inference import PriceInference

class MLStrategy(BaseStrategy):
    """
    Stratégie combinant analyse technique et ML.
    """
    def __init__(self, model_path):
        super().__init__()
        model = ModelLoader.load(model_path)
        self.inference = PriceInference(model)
    
    def generate_signal(self, data):
        """
        Génère un signal en combinant technique et ML.
        """
        # Signal technique
        technical = self._technical_analysis(data)
        
        # Prédiction ML
        ml_result = self.inference.predict(data)
        
        if not ml_result['success']:
            return technical
        
        # Combiner
        price_change = ml_result['price_change_pct']
        
        if price_change > 2.0:  # +2%
            return 'BUY'
        elif price_change < -2.0:  # -2%
            return 'SELL'
        else:
            return technical
```

### Exemple 8 : Monitoring des Performances

```python
import time
from collections import deque

class PerformanceMonitor:
    def __init__(self):
        self.latencies = deque(maxlen=100)
        self.errors = []
    
    def record(self, latency, success):
        self.latencies.append(latency)
        if not success:
            self.errors.append(time.time())
    
    def get_stats(self):
        if not self.latencies:
            return {}
        
        import statistics
        return {
            'avg_latency': statistics.mean(self.latencies),
            'min_latency': min(self.latencies),
            'max_latency': max(self.latencies),
            'error_rate': len(self.errors) / len(self.latencies)
        }

# Utilisation
monitor = PerformanceMonitor()

for data in data_list:
    start = time.time()
    result = inference.predict(data)
    latency = time.time() - start
    
    monitor.record(latency, result['success'])

stats = monitor.get_stats()
print(f"Latence moyenne: {stats['avg_latency']:.3f}s")
print(f"Taux d'erreur: {stats['error_rate']:.2%}")
```

## Exemples Complets

### Script Complet : Prédiction de Prix en Temps Réel

```python
"""
Script pour prédire le prix en temps réel avec inference distribuée.
"""

from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference
from exchanges.core import ExchangeManager
import time

def main():
    # Charger le modèle
    model = ModelLoader.load('/opt/cryptocluster/ai/models/price_predictor_light.pkl')
    if model is None:
        print("Erreur: Impossible de charger le modèle")
        return
    
    # Créer le pipeline
    inference = PriceInference(model)
    
    # Initialiser l'exchange
    manager = ExchangeManager()
    exchange = manager.register_exchange('binance')
    
    while True:
        try:
            # Récupérer les données actuelles
            ticker = exchange.fetch_ticker('BTC/USDT')
            ohlcv = exchange.fetch_ohlcv('BTC/USDT', '1m', limit=100)
            
            # Calculer les indicateurs (simplifié)
            indicators = calculate_indicators(ohlcv)
            
            # Préparer les données
            data = {
                'ohlcv': ohlcv[-1][1:],  # open, high, low, close, volume
                'indicators': indicators
            }
            
            # Prédire
            result = inference.predict(data)
            
            if result['success']:
                print(f"Prix actuel: ${result['current_price']:,.2f}")
                print(f"Prix prédit: ${result['predicted_price']:,.2f}")
                print(f"Variation: {result['price_change_pct']:.2f}%")
            
            # Attendre 1 minute
            time.sleep(60)
            
        except KeyboardInterrupt:
            break
        except Exception as e:
            print(f"Erreur: {e}")
            time.sleep(10)

if __name__ == '__main__':
    main()
```

## Résumé

Ces exemples montrent comment :
1. Charger et utiliser les modèles
2. Faire des prédictions simples et en batch
3. Distribuer l'inference avec Dispy
4. Intégrer avec les stratégies de trading
5. Monitorer les performances

Pour plus de détails, voir les guides complets dans ce dossier.

