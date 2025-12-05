"""
Provider CryptoPanic pour récupérer les actualités crypto agrégées
CryptoPanic agrège les news depuis de nombreuses sources crypto
"""

import requests
import logging
from datetime import datetime
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class CryptoPanicProvider(BaseSocialProvider):
    """
    Provider pour récupérer les actualités depuis CryptoPanic API.
    
    CryptoPanic agrège les news depuis :
    - CoinDesk, CoinTelegraph, The Block
    - Reddit, Twitter
    - Blogs crypto
    - Et bien d'autres sources
    
    API gratuite disponible : https://cryptopanic.com/developers/api/
    """
    
    BASE_URL = "https://cryptopanic.com/api/v1"
    
    def __init__(self, config=None):
        super().__init__("cryptopanic", config)
        self.api_key = self.config.get("api_key")
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _do_initialize(self):
        """Initialise la session HTTP."""
        try:
            self.session = requests.Session()
            
            # CryptoPanic fonctionne sans clé API mais avec des limites
            # Avec clé API : plus de requêtes
            if self.api_key:
                logger.info("CryptoPanic initialisé avec clé API")
            else:
                logger.info("CryptoPanic initialisé sans clé API (limites réduites)")
            
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation CryptoPanic: {e}")
            return False
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche des actualités contenant la requête.
        
        Args:
            query: Terme de recherche (symbole crypto ou mot-clé)
            limit: Nombre maximum d'articles (max 100)
            since: Date de début (non supporté par l'API, filtré après)
            until: Date de fin (non supporté par l'API, filtré après)
        
        Returns:
            Liste de dictionnaires avec les actualités
        """
        if not self.is_initialized:
            logger.error("Provider CryptoPanic non initialisé")
            return []
        
        try:
            # Construire les paramètres
            params = {
                "filter": "hot",  # hot, rising, new
            }
            
            # Filtrer par crypto si possible
            symbol = self._extract_symbol(query)
            if symbol:
                params["currencies"] = symbol
            
            # CryptoPanic nécessite auth_token même en mode public
            # Si pas de clé API, on ne peut pas utiliser l'API
            if not self.api_key:
                logger.warning("CryptoPanic nécessite une clé API (auth_token)")
                return []
            
            params["auth_token"] = self.api_key
            
            # Faire la requête
            url = f"{self.BASE_URL}/posts/"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            # Normaliser les résultats
            articles = []
            
            if "results" in data:
                for item in data["results"][:limit]:
                    # Parser la date
                    created_at = item.get("created_at", "")
                    try:
                        if created_at:
                            # Format: "2024-01-01T12:00:00Z"
                            created_dt = datetime.fromisoformat(created_at.replace("Z", "+00:00"))
                            created_iso = created_dt.isoformat()
                        else:
                            created_iso = datetime.utcnow().isoformat()
                    except:
                        created_iso = datetime.utcnow().isoformat()
                    
                    # Filtrer par date si nécessaire
                    if since:
                        since_dt = self._to_datetime(since)
                        if created_dt < since_dt:
                            continue
                    if until:
                        until_dt = self._to_datetime(until)
                        if created_dt > until_dt:
                            continue
                    
                    # Vérifier que l'article contient la requête
                    title = item.get("title", "").lower()
                    if query.lower() not in title and query.upper() not in title:
                        # Vérifier aussi dans les métadonnées
                        currencies = item.get("currencies", [])
                        currency_codes = [c.get("code", "") for c in currencies]
                        if query.upper() not in currency_codes:
                            continue
                    
                    normalized_article = {
                        "id": str(item.get("id", "")),
                        "title": item.get("title", ""),
                        "description": item.get("title", ""),  # CryptoPanic n'a pas de description séparée
                        "content": item.get("title", ""),
                        "author": item.get("source", {}).get("title", "unknown"),
                        "source_name": item.get("source", {}).get("title", "unknown"),
                        "url": item.get("url", ""),
                        "image_url": item.get("source", {}).get("icon", ""),
                        "published_at": created_iso,
                        "votes": item.get("votes", {}).get("positive", 0) - item.get("votes", {}).get("negative", 0),
                        "currencies": [c.get("code", "") for c in item.get("currencies", [])],
                        "provider": "cryptopanic"
                    }
                    
                    articles.append(normalized_article)
            
            logger.info(f"Récupéré {len(articles)} articles CryptoPanic pour '{query}'")
            return articles
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur requête CryptoPanic API: {e}")
            if hasattr(e, "response") and e.response is not None:
                logger.error(f"Réponse: {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"Erreur recherche CryptoPanic: {e}")
            return []
    
    def _extract_symbol(self, query):
        """
        Extrait un symbole crypto de la requête si possible.
        
        Args:
            query: Requête de recherche
        
        Returns:
            Symbole crypto ou None
        """
        # Mapping des symboles
        symbol_mapping = {
            "bitcoin": "BTC",
            "ethereum": "ETH",
            "binance coin": "BNB",
            "solana": "SOL",
            "ripple": "XRP",
            "cardano": "ADA",
            "polkadot": "DOT",
            "polygon": "MATIC",
            "chainlink": "LINK",
            "avalanche": "AVAX",
            "uniswap": "UNI",
            "litecoin": "LTC",
            "cosmos": "ATOM"
        }
        
        query_lower = query.lower()
        for name, symbol in symbol_mapping.items():
            if name in query_lower or symbol in query.upper():
                return symbol
        
        # Essayer de détecter directement un symbole
        if len(query) <= 5 and query.isupper():
            return query
        
        return None
    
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
            "votes",
            "currencies",
            "provider"
        ]

