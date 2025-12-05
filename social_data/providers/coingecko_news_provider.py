"""
Provider CoinGecko News pour récupérer les actualités crypto
Utilise l'API CoinGecko (déjà utilisée pour les métadonnées)
"""

import requests
import logging
from datetime import datetime
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class CoinGeckoNewsProvider(BaseSocialProvider):
    """
    Provider pour récupérer les actualités depuis CoinGecko API.
    
    CoinGecko fournit des actualités crypto depuis diverses sources.
    Utilise la même API que le module crypto_metadata.
    """
    
    BASE_URL = "https://api.coingecko.com/api/v3"
    
    def __init__(self, config=None):
        super().__init__("coingecko_news", config)
        self.api_key = self.config.get("api_key")
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _do_initialize(self):
        """Initialise la session HTTP."""
        try:
            self.session = requests.Session()
            
            if self.api_key:
                self.session.headers.update({
                    "x-cg-demo-api-key": self.api_key
                })
            
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation CoinGecko News: {e}")
            return False
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche des actualités contenant la requête.
        
        Args:
            query: Terme de recherche
            limit: Nombre maximum d'articles
            since: Date de début (non supporté directement par l'API)
            until: Date de fin (non supporté directement par l'API)
        
        Returns:
            Liste de dictionnaires avec les actualités
        """
        if not self.is_initialized:
            logger.error("Provider CoinGecko News non initialisé")
            return []
        
        try:
            # CoinGecko News API endpoint
            # L'API CoinGecko n'a pas d'endpoint news direct dans la v3
            # Ce provider est prêt pour une future mise à jour de l'API
            logger.warning("CoinGecko News API n'est pas disponible dans la v3")
            logger.warning("Utilise CryptoPanic ou NewsAPI pour les actualités")
            return []
            # Code commenté - API non disponible
            # response.raise_for_status()
            # data = response.json()
            # ... traitement des données ...
            
            return []
            
        except Exception as e:
            logger.error(f"Erreur recherche CoinGecko News: {e}")
            return []
    
    def _to_datetime(self, dt):
        """Convertit une date en datetime."""
        if isinstance(dt, datetime):
            return dt
        elif isinstance(dt, str):
            try:
                return datetime.fromisoformat(dt.replace("Z", "+00:00"))
            except:
                return datetime.utcnow()
        return datetime.utcnow()
    
    def get_supported_fields(self):
        """Retourne les champs supportés."""
        return [
            "id",
            "title",
            "description",
            "content",
            "author",
            "source_name",
            "url",
            "image_url",
            "published_at",
            "provider"
        ]

