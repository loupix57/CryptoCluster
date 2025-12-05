"""
Provider Reddit spécialisé pour les subreddits crypto
Améliore le provider Reddit de base avec des fonctionnalités spécifiques crypto
"""

import requests
import logging
from datetime import datetime
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class RedditCryptoProvider(BaseSocialProvider):
    """
    Provider Reddit spécialisé pour les subreddits crypto.
    
    Se concentre sur les subreddits crypto populaires :
    - r/CryptoCurrency
    - r/Bitcoin
    - r/ethereum
    - r/CryptoMarkets
    - r/defi
    - etc.
    """
    
    BASE_URL = "https://www.reddit.com"
    
    # Subreddits crypto populaires
    CRYPTO_SUBREDDITS = [
        "CryptoCurrency",
        "Bitcoin",
        "ethereum",
        "CryptoMarkets",
        "defi",
        "altcoin",
        "CryptoTechnology",
        "cryptostreetbets"
    ]
    
    def __init__(self, config=None):
        super().__init__("reddit_crypto", config)
        self.client_id = self.config.get("client_id")
        self.client_secret = self.config.get("client_secret")
        self.user_agent = self.config.get("user_agent", "CryptoCluster/0.1.0")
        self.timeout = self.config.get("timeout", 30)
        self.session = None
        self.access_token = None
    
    def _do_initialize(self):
        """Initialise la session HTTP avec authentification optionnelle."""
        try:
            self.session = requests.Session()
            self.session.headers.update({
                "User-Agent": self.user_agent
            })
            
            # Authentification optionnelle
            if self.client_id and self.client_secret:
                self._authenticate()
            
            return True
        except Exception as e:
            logger.error(f"Erreur initialisation Reddit Crypto: {e}")
            return False
    
    def _authenticate(self):
        """Authentifie avec Reddit OAuth2."""
        try:
            auth_url = f"{self.BASE_URL}/api/v1/access_token"
            auth = requests.auth.HTTPBasicAuth(self.client_id, self.client_secret)
            data = {"grant_type": "client_credentials"}
            headers = {"User-Agent": self.user_agent}
            
            response = requests.post(
                auth_url,
                auth=auth,
                data=data,
                headers=headers,
                timeout=self.timeout
            )
            response.raise_for_status()
            
            token_data = response.json()
            self.access_token = token_data.get("access_token")
            
            if self.access_token:
                self.session.headers.update({
                    "Authorization": f"bearer {self.access_token}"
                })
                logger.info("Authentification Reddit réussie")
            
        except Exception as e:
            logger.warning(f"Échec authentification Reddit (utilisation sans auth): {e}")
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche dans les subreddits crypto.
        
        Args:
            query: Terme de recherche
            limit: Nombre maximum de posts
            since: Date de début
            until: Date de fin
        
        Returns:
            Liste de dictionnaires avec les posts
        """
        if not self.is_initialized:
            logger.error("Provider Reddit Crypto non initialisé")
            return []
        
        all_posts = []
        
        # Rechercher dans chaque subreddit crypto
        for subreddit in self.CRYPTO_SUBREDDITS[:3]:  # Limiter à 3 subreddits pour éviter trop de requêtes
            try:
                url = f"{self.BASE_URL}/r/{subreddit}/search.json"
                
                params = {
                    "q": query,
                    "sort": "relevance",
                    "limit": min(limit // len(self.CRYPTO_SUBREDDITS[:3]), 25),
                    "restrict_sr": "true"  # Recherche uniquement dans ce subreddit
                }
                
                response = self.session.get(url, params=params, timeout=self.timeout)
                response.raise_for_status()
                
                data = response.json()
                
                if "data" in data and "children" in data["data"]:
                    for child in data["data"]["children"]:
                        post_data = child.get("data", {})
                        
                        # Filtrer par date
                        created_utc = post_data.get("created_utc", 0)
                        if since:
                            since_ts = self._to_timestamp(since)
                            if created_utc < since_ts:
                                continue
                        if until:
                            until_ts = self._to_timestamp(until)
                            if created_utc > until_ts:
                                continue
                        
                        normalized_post = {
                            "id": post_data.get("id"),
                            "title": post_data.get("title", ""),
                            "text": post_data.get("selftext", ""),
                            "author": post_data.get("author", "unknown"),
                            "subreddit": post_data.get("subreddit", subreddit),
                            "created_at": datetime.fromtimestamp(created_utc).isoformat(),
                            "created_utc": created_utc,
                            "score": post_data.get("score", 0),
                            "upvote_ratio": post_data.get("upvote_ratio", 0),
                            "num_comments": post_data.get("num_comments", 0),
                            "url": post_data.get("url", ""),
                            "permalink": f"{self.BASE_URL}{post_data.get('permalink', '')}",
                            "source": "reddit_crypto"
                        }
                        
                        all_posts.append(normalized_post)
                
            except Exception as e:
                logger.warning(f"Erreur recherche dans r/{subreddit}: {e}")
                continue
        
        # Trier par score et limiter
        all_posts.sort(key=lambda x: x.get("score", 0), reverse=True)
        all_posts = all_posts[:limit]
        
        logger.info(f"Récupéré {len(all_posts)} posts Reddit crypto pour '{query}'")
        return all_posts
    
    def _to_timestamp(self, dt):
        """Convertit une date en timestamp Unix."""
        if isinstance(dt, datetime):
            return dt.timestamp()
        elif isinstance(dt, (int, float)):
            return dt
        elif isinstance(dt, str):
            try:
                return datetime.fromisoformat(dt.replace("Z", "+00:00")).timestamp()
            except:
                return 0
        return 0
    
    def get_supported_fields(self):
        """Retourne les champs supportés."""
        return [
            "id",
            "title",
            "text",
            "author",
            "subreddit",
            "created_at",
            "score",
            "upvote_ratio",
            "num_comments",
            "url",
            "permalink",
            "source"
        ]

