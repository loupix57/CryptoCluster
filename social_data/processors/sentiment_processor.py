"""
Processor pour analyser le sentiment
Analyse le sentiment des textes (basique, peut être étendu avec NLP)
"""

import logging
from social_data.processors.base_processor import BaseProcessor

logger = logging.getLogger(__name__)


class SentimentProcessor(BaseProcessor):
    """
    Processor qui analyse le sentiment des textes.
    
    Version basique avec analyse de mots-clés.
    Peut être étendu avec un vrai modèle NLP.
    """
    
    def __init__(self, next_processor=None):
        """Initialise le processor de sentiment."""
        super().__init__(next_processor)
        
        # Mots-clés positifs et négatifs (basique)
        self.positive_words = [
            "bullish", "moon", "pump", "buy", "good", "great", "amazing",
            "rise", "up", "gain", "profit", "success", "win"
        ]
        self.negative_words = [
            "bearish", "dump", "crash", "sell", "bad", "terrible", "awful",
            "fall", "down", "loss", "fail", "scam", "fraud"
        ]
    
    def _do_process(self, data):
        """Analyse le sentiment de chaque item."""
        if not data:
            return data
        
        for item in data:
            text = item.get("text", "").lower()
            
            # Compter les mots positifs et négatifs
            positive_count = sum(1 for word in self.positive_words if word in text)
            negative_count = sum(1 for word in self.negative_words if word in text)
            
            # Calculer le sentiment
            if positive_count > negative_count:
                sentiment = "positive"
                score = min(1.0, (positive_count - negative_count) / 10.0)
            elif negative_count > positive_count:
                sentiment = "negative"
                score = -min(1.0, (negative_count - positive_count) / 10.0)
            else:
                sentiment = "neutral"
                score = 0.0
            
            item["sentiment"] = sentiment
            item["sentiment_score"] = score
        
        logger.debug(f"Analyse de sentiment: {len(data)} items")
        return data

