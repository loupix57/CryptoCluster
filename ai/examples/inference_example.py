"""
Exemple d'utilisation de l'inference ML sur Raspberry Pi
"""

import logging
from ai.ml.model_loader import ModelLoader
from ai.ml.inference.price_inference import PriceInference
from ai.ml.inference.pattern_inference import PatternInference

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def example_price_inference():
    """
    Exemple d'inference pour prédiction de prix.
    """
    logger.info("=== Exemple d'inference de prix ===")
    
    # Charger un modèle pré-entraîné
    model = ModelLoader.load('models/price_predictor_light.pkl')
    
    if model is None:
        logger.error("Impossible de charger le modèle")
        return
    
    # Créer un pipeline d'inference
    inference = PriceInference(model)
    
    # Données d'exemple (OHLCV + indicateurs)
    data = {
        'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0],  # open, high, low, close, volume
        'indicators': {
            'rsi': 55.0,
            'macd': [100.0, 50.0, 50.0],  # macd, signal, histogram
            'sma_20': 50000.0,
            'sma_50': 49000.0,
            'bb_upper': 51000.0,
            'bb_lower': 49000.0
        }
    }
    
    # Faire une prédiction
    result = inference.predict(data)
    
    logger.info(f"Résultat: {result}")
    
    if result['success']:
        logger.info(f"Prix actuel: {result.get('current_price')}")
        logger.info(f"Prix prédit: {result.get('predicted_price')}")
        logger.info(f"Variation: {result.get('price_change_pct'):.2f}%")


def example_pattern_inference():
    """
    Exemple d'inference pour classification de patterns.
    """
    logger.info("=== Exemple d'inference de patterns ===")
    
    # Charger un modèle pré-entraîné
    model = ModelLoader.load('models/pattern_classifier_light.pkl')
    
    if model is None:
        logger.error("Impossible de charger le modèle")
        return
    
    # Créer un pipeline d'inference
    inference = PatternInference(model)
    
    # Données d'exemple (OHLCV)
    data = {
        'ohlcv': [50000.0, 51000.0, 49500.0, 50500.0, 1000.0]  # open, high, low, close, volume
    }
    
    # Faire une prédiction
    result = inference.predict(data)
    
    logger.info(f"Résultat: {result}")
    
    if result['success']:
        logger.info(f"Pattern détecté: {result.get('pattern')}")


if __name__ == '__main__':
    # Exemple d'inference de prix
    example_price_inference()
    
    print()
    
    # Exemple d'inference de patterns
    example_pattern_inference()

