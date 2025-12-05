"""
Processor pour normaliser les données
Uniformise le format des données de différents providers
"""

import logging
from datetime import datetime
from social_data.processors.base_processor import BaseProcessor

logger = logging.getLogger(__name__)


class NormalizeProcessor(BaseProcessor):
    """
    Processor qui normalise les données de différents providers.
    
    Uniformise le format pour faciliter le traitement ultérieur.
    """
    
    def _do_process(self, data):
        """Normalise les données."""
        if not data:
            return data
        
        normalized = []
        
        for item in data:
            normalized_item = {
                "id": item.get("id", ""),
                "text": self._extract_text(item),
                "author": self._extract_author(item),
                "timestamp": self._normalize_timestamp(item),
                "source": item.get("source", "unknown"),
                "url": item.get("url", item.get("permalink", "")),
                "score": self._extract_score(item),
                "raw": item  # Garder les données brutes
            }
            
            normalized.append(normalized_item)
        
        logger.debug(f"Normalisation: {len(data)} items")
        return normalized
    
    def _extract_text(self, item):
        """Extrait le texte de l'item."""
        return item.get("text", "") or item.get("title", "") or item.get("description", "")
    
    def _extract_author(self, item):
        """Extrait l'auteur de l'item."""
        author = item.get("author", {})
        if isinstance(author, dict):
            return author.get("username", author.get("name", "unknown"))
        return str(author) if author else "unknown"
    
    def _normalize_timestamp(self, item):
        """Normalise le timestamp."""
        timestamp = item.get("created_at") or item.get("published_at") or item.get("timestamp")
        
        if isinstance(timestamp, datetime):
            return timestamp.isoformat()
        elif isinstance(timestamp, str):
            return timestamp
        elif isinstance(timestamp, (int, float)):
            return datetime.fromtimestamp(timestamp).isoformat()
        
        return datetime.utcnow().isoformat()
    
    def _extract_score(self, item):
        """Extrait le score de l'item."""
        metrics = item.get("metrics", {})
        if metrics:
            return metrics.get("like_count", 0) + metrics.get("retweet_count", 0)
        
        return item.get("score", 0)

