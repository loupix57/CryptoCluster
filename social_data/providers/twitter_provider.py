"""
Provider Twitter/X pour récupérer tweets et mentions
Utilise l'API Twitter v2
"""

import requests
import logging
from datetime import datetime, timedelta
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class TwitterProvider(BaseSocialProvider):
    """
    Provider pour récupérer les données depuis Twitter/X API v2.
    
    Twitter/X fournit :
    - Tweets contenant des mots-clés
    - Mentions de comptes
    - Hashtags
    - Métadonnées (likes, retweets, replies)
    """
    
    BASE_URL = "https://api.twitter.com/2"
    
    def __init__(self, config=None):
        super().__init__("twitter", config)
        self.bearer_token = self.config.get("bearer_token")
        self.client_id = self.config.get("client_id")  # OAuth 2.0 Client ID
        self.client_secret = self.config.get("client_secret")  # OAuth 2.0 Client Secret
        self.api_key = self.config.get("api_key")  # Ancien format (OAuth 1.0a)
        self.api_secret = self.config.get("api_secret")  # Ancien format (OAuth 1.0a)
        self.timeout = self.config.get("timeout", 30)
        self.session = None
    
    def _get_bearer_token_from_oauth2(self):
        """
        Obtient un Bearer Token depuis Client ID et Client Secret (OAuth 2.0).
        
        Returns:
            Bearer Token ou None si échec
        """
        try:
            import base64
            
            # Encoder Client ID et Secret en base64
            credentials = f"{self.client_id}:{self.client_secret}"
            encoded_credentials = base64.b64encode(credentials.encode()).decode()
            
            # Requête pour obtenir le Bearer Token
            token_url = "https://api.twitter.com/oauth2/token"
            headers = {
                "Authorization": f"Basic {encoded_credentials}",
                "Content-Type": "application/x-www-form-urlencoded;charset=UTF-8"
            }
            data = {"grant_type": "client_credentials"}
            
            response = requests.post(token_url, headers=headers, data=data, timeout=self.timeout)
            response.raise_for_status()
            
            token_data = response.json()
            bearer_token = token_data.get("access_token")
            
            if bearer_token:
                logger.info("Bearer Token obtenu avec succès via OAuth 2.0")
                return bearer_token
            else:
                logger.error("Bearer Token non trouvé dans la réponse OAuth 2.0")
                return None
                
        except Exception as e:
            logger.error(f"Erreur obtention Bearer Token via OAuth 2.0: {e}")
            return None
    
    def _do_initialize(self):
        """Initialise la session HTTP avec authentification."""
        try:
            self.session = requests.Session()
            
            # Méthode 1 : Bearer Token directement fourni (le plus simple)
            if self.bearer_token:
                self.session.headers.update({
                    "Authorization": f"Bearer {self.bearer_token}"
                })
                logger.info("Authentification Twitter avec Bearer Token direct")
                return True
            
            # Méthode 2 : OAuth 2.0 avec Client ID et Secret (obtenir Bearer Token)
            elif self.client_id and self.client_secret:
                bearer_token = self._get_bearer_token_from_oauth2()
                if bearer_token:
                    self.bearer_token = bearer_token
                    self.session.headers.update({
                        "Authorization": f"Bearer {bearer_token}"
                    })
                    logger.info("Authentification Twitter avec OAuth 2.0 (Client ID/Secret)")
                    return True
                else:
                    logger.error("Échec obtention Bearer Token via OAuth 2.0")
                    return False
            
            # Méthode 3 : Ancien format (OAuth 1.0a) - non supporté pour l'instant
            elif self.api_key and self.api_secret:
                logger.warning("API key/secret (OAuth 1.0a) fournis mais non supportés pour API v2")
                logger.warning("Utilise Client ID/Secret (OAuth 2.0) ou Bearer Token direct")
                return False
            
            # Aucune méthode d'authentification
            else:
                logger.warning("Aucune méthode d'authentification Twitter fournie")
                logger.warning("Fournis soit TWITTER_BEARER_TOKEN, soit TWITTER_CLIENT_ID + TWITTER_CLIENT_SECRET")
                return False
            
        except Exception as e:
            logger.error(f"Erreur initialisation Twitter: {e}")
            return False
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche des tweets contenant la requête.
        
        Args:
            query: Terme de recherche
            limit: Nombre maximum de tweets (max 100 par requête)
            since: Date de début (datetime ou string ISO)
            until: Date de fin (datetime ou string ISO)
        
        Returns:
            Liste de dictionnaires avec les tweets
        """
        if not self.is_initialized:
            logger.error("Provider Twitter non initialisé")
            return []
        
        if not self.bearer_token:
            logger.warning("Bearer Token manquant, impossible de faire des requêtes")
            return []
        
        try:
            # Construire les paramètres de recherche
            params = {
                "query": query,
                "max_results": min(limit, 100),  # Max 100 par requête
                "tweet.fields": "created_at,author_id,public_metrics,lang,text",
                "user.fields": "username,name,verified",
                "expansions": "author_id"
            }
            
            # Ajouter les dates si fournies
            if since:
                if isinstance(since, datetime):
                    params["start_time"] = since.isoformat() + "Z"
                else:
                    params["start_time"] = since if since.endswith("Z") else since + "Z"
            
            if until:
                if isinstance(until, datetime):
                    params["end_time"] = until.isoformat() + "Z"
                else:
                    params["end_time"] = until if until.endswith("Z") else until + "Z"
            
            # Faire la requête
            url = f"{self.BASE_URL}/tweets/search/recent"
            response = self.session.get(url, params=params, timeout=self.timeout)
            response.raise_for_status()
            
            data = response.json()
            
            # Normaliser les résultats
            tweets = []
            users_map = {}
            
            # Créer un mapping des utilisateurs
            if "includes" in data and "users" in data["includes"]:
                for user in data["includes"]["users"]:
                    users_map[user["id"]] = user
            
            # Traiter les tweets
            if "data" in data:
                for tweet in data["data"]:
                    author_id = tweet.get("author_id")
                    author_info = users_map.get(author_id, {})
                    
                    normalized_tweet = {
                        "id": tweet.get("id"),
                        "text": tweet.get("text", ""),
                        "author": {
                            "id": author_id,
                            "username": author_info.get("username", "unknown"),
                            "name": author_info.get("name", "Unknown"),
                            "verified": author_info.get("verified", False)
                        },
                        "created_at": tweet.get("created_at"),
                        "metrics": tweet.get("public_metrics", {}),
                        "lang": tweet.get("lang", "unknown"),
                        "source": "twitter"
                    }
                    
                    tweets.append(normalized_tweet)
            
            logger.info(f"Récupéré {len(tweets)} tweets pour '{query}'")
            return tweets
            
        except requests.exceptions.RequestException as e:
            logger.error(f"Erreur requête Twitter API: {e}")
            if hasattr(e, "response") and e.response is not None:
                logger.error(f"Réponse: {e.response.text}")
            return []
        except Exception as e:
            logger.error(f"Erreur recherche Twitter: {e}")
            return []
    
    def get_supported_fields(self):
        """Retourne les champs supportés."""
        return [
            "id",
            "text",
            "author",
            "created_at",
            "metrics",
            "lang",
            "source"
        ]

