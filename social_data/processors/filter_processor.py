"""
Processor pour filtrer les données
Filtre les données selon des critères
"""

import logging
from social_data.processors.base_processor import BaseProcessor

logger = logging.getLogger(__name__)


class FilterProcessor(BaseProcessor):
    """
    Processor qui filtre les données selon des critères.
    
    Permet de filtrer par :
    - Nombre minimum de likes/upvotes
    - Langue
    - Date
    - Mots-clés
    """
    
    def __init__(self, min_score=0, languages=None, keywords=None, next_processor=None):
        """
        Initialise le processor de filtrage.
        
        Args:
            min_score: Score minimum (likes, upvotes, etc.)
            languages: Liste de langues acceptées (None = toutes)
            keywords: Liste de mots-clés à exclure (None = aucun)
            next_processor: Processor suivant
        """
        super().__init__(next_processor)
        self.min_score = min_score
        self.languages = languages or []
        self.keywords = keywords or []
    
    def _do_process(self, data):
        """Filtre les données selon les critères."""
        if not data:
            return data
        
        filtered = []
        
        for item in data:
            # Filtrer par score
            score = self._get_score(item)
            if score < self.min_score:
                continue
            
            # Filtrer par langue
            if self.languages:
                lang = item.get("lang") or item.get("language", "").lower()
                if lang and lang not in [l.lower() for l in self.languages]:
                    continue
            
            # Filtrer par mots-clés exclus
            if self.keywords:
                text = (item.get("text", "") + " " + item.get("title", "")).lower()
                if any(keyword.lower() in text for keyword in self.keywords):
                    continue
            
            filtered.append(item)
        
        logger.debug(f"Filtrage: {len(data)} -> {len(filtered)} items")
        return filtered
    
    def _get_score(self, item):
        """Extrait le score d'un item (likes, upvotes, etc.)."""
        # Essayer différents champs selon le provider
        metrics = item.get("metrics", {})
        if metrics:
            return metrics.get("like_count", 0) + metrics.get("retweet_count", 0)
        
        return item.get("score", item.get("upvote_ratio", 0) * item.get("num_comments", 0))

