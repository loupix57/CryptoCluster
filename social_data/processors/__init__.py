"""
Processors pour le traitement des données
Pattern Chain of Responsibility pour traiter les données étape par étape
"""

from social_data.processors.base_processor import BaseProcessor
from social_data.processors.filter_processor import FilterProcessor
from social_data.processors.normalize_processor import NormalizeProcessor
from social_data.processors.sentiment_processor import SentimentProcessor

__all__ = [
    "BaseProcessor",
    "FilterProcessor",
    "NormalizeProcessor",
    "SentimentProcessor"
]

