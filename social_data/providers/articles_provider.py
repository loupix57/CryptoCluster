"""
Provider Articles pour récupérer articles crypto depuis différentes sources
Utilise NewsAPI et d'autres sources
"""

import requests
import logging
from datetime import datetime, timedelta
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class ArticlesProvider(BaseSocialProvider):
    """
    Provider pour récupérer les articles depuis différentes sources.
    
    Sources supportées :
    - NewsAPI (articles généraux)
    - CoinDesk (via scraping ou API si disponible)
    - CoinTelegraph (via scraping ou API si disponible)
    """
    
    NEWSAPI_URL = "https://newsapi.org/v2"
    
    def __init__(self, config=None):
        super().__init__("articles", config)
        self.newsapi_key = self.config.get("newsapi_key")
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _do_initialize(self):
        """Initialise la session HTTP."""
        try:
            self.session = requests.Session()
            
            if self.newsapi_key:
                self.session.headers.update({
                    "X-Api-Key": self.newsapi_key
                })
            
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation Articles: {e}")
            return False
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche des articles contenant la requête.
        
        Args:
            query: Terme de recherche
            limit: Nombre maximum d'articles (max 100 par requête)
            since: Date de début (datetime ou string ISO)
            until: Date de fin (datetime ou string ISO)
        
        Returns:
            Liste de dictionnaires avec les articles
        """
        if not self.is_initialized:
            logger.error("Provider Articles non initialisé")
            return []
        
        articles = []
        
        # Utiliser NewsAPI si disponible
        if self.newsapi_key:
            articles.extend(self._search_newsapi(query, limit, since, until))
        
        # On pourrait ajouter d'autres sources ici
        # articles.extend(self._search_coindesk(query, limit, since, until))
        
        logger.info(f"Récupéré {len(articles)} articles pour '{query}'")
        return articles
    
    def _search_newsapi(self, query, limit, since, until):
        """Recherche via NewsAPI."""
        try:
            url = f"{self.NEWSAPI_URL}/everything"
            
            params = {
                "q": f"{query} cryptocurrency OR crypto",
                "language": "en",
                "sortBy": "relevancy",
                "pageSize": min(limit, 100),  # Max 100 par requête
            }
            
            # NewsAPI utilise des dates au format YYYY-MM-DD
            if since:
                if isinstance(since, datetime):
                    params["from"] = since.strftime("%Y-%m-%d")
                elif isinstance(since, str):
                    try:
                        dt = datetime.fromisoformat(since.replace("Z", ""))
                        params["from"] = dt.strftime("%Y-%m-%d")
                    except:
                        pass
            
            if until:
                if isinstance(until, datetime):
                    params["to"] = until.strftime("%Y-%m-%d")
                elif isinstance(until, str):
                    try:
                        dt = datetime.fromisoformat(until.replace("Z", ""))
                        params["to"] = dt.strftime("%Y-%m-%d")
                    except:
                        pass
            
            # Si pas de date, limiter à 1 mois (limite NewsAPI gratuite)
            if not since and not until:
                month_ago = datetime.utcnow() - timedelta(days=30)
                params["from"] = month_ago.strftime("%Y-%m-%d")
            
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            articles = []
            if "articles" in data:
                for article in data["articles"]:
                    # Parser la date
                    published_at = article.get("publishedAt", "")
                    try:
                        if published_at:
                            published_dt = datetime.fromisoformat(published_at.replace("Z", "+00:00"))
                            published_iso = published_dt.isoformat()
                        else:
                            published_iso = datetime.utcnow().isoformat()
                    except:
                        published_iso = datetime.utcnow().isoformat()
                    
                    normalized_article = {
                        "id": article.get("url", ""),  # Utiliser l'URL comme ID
                        "title": article.get("title", ""),
                        "description": article.get("description", ""),
                        "content": article.get("content", ""),
                        "author": article.get("author", "unknown"),
                        "source_name": article.get("source", {}).get("name", "unknown"),
                        "url": article.get("url", ""),
                        "image_url": article.get("urlToImage", ""),
                        "published_at": published_iso,
                        "provider": "newsapi"
                    }
                    
                    articles.append(normalized_article)
            
            return articles
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur requête NewsAPI: {e}")
            if hasattr(e, "response") and e.response is not None:
                logger.error(f"Réponse: {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"Erreur recherche NewsAPI: {e}")
            return []
    
    def get_supported_fields(self):
        """Retourne les champs supportés."""
        return [
            "id",
            "title",
            "description",
            "content",
            "author",
            "source",
            "url",
            "image_url",
            "published_at"
        ]

