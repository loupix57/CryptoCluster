"""
Module AI - Intelligence Artificielle pour Trading Crypto

Architecture adaptée aux contraintes d'un cluster de Raspberry Pi 3B+.
Principe : Training sur PC/Cloud → Inference distribuée sur Raspberry Pi
"""

__all__ = [
    'MLModel',
    'ModelLoader',
    'ModelFactory',
    'SentimentAnalyzer',
    'AnomalyDetector',
    'RLAgent',
]

# Lazy imports pour éviter les problèmes avec Dispy
def _lazy_import():
    """Import paresseux des modules pour éviter les problèmes avec Dispy"""
    from .ml.base_model import MLModel
    from .ml.model_loader import ModelLoader
    from .ml.model_factory import ModelFactory
    from .nlp.sentiment_analyzer import SentimentAnalyzer
    from .anomaly.base_detector import AnomalyDetector
    from .rl.base_agent import RLAgent
    return MLModel, ModelLoader, ModelFactory, SentimentAnalyzer, AnomalyDetector, RLAgent

# Proxy pour les imports
def __getattr__(name):
    if name in ('MLModel', 'ModelLoader', 'ModelFactory', 'SentimentAnalyzer', 'AnomalyDetector', 'RLAgent'):
        MLModel, ModelLoader, ModelFactory, SentimentAnalyzer, AnomalyDetector, RLAgent = _lazy_import()
        if name == 'MLModel':
            return MLModel
        elif name == 'ModelLoader':
            return ModelLoader
        elif name == 'ModelFactory':
            return ModelFactory
        elif name == 'SentimentAnalyzer':
            return SentimentAnalyzer
        elif name == 'AnomalyDetector':
            return AnomalyDetector
        elif name == 'RLAgent':
            return RLAgent
    raise AttributeError(f"module '{__name__}' has no attribute '{name}'")

