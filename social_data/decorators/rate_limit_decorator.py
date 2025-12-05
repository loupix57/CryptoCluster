"""
Decorator pour ajouter le rate limiting aux providers
Limite le nombre de requêtes par période de temps
"""

import time
import logging
from collections import deque
from social_data.decorators.base_decorator import BaseProviderDecorator

logger = logging.getLogger(__name__)


class RateLimitDecorator(BaseProviderDecorator):
    """
    Decorator qui ajoute le rate limiting aux providers.
    
    Limite le nombre de requêtes par période de temps pour éviter
    de dépasser les limites des APIs.
    """
    
    def __init__(self, provider, config=None):
        """
        Initialise le decorator de rate limiting.
        
        Args:
            provider: Provider à envelopper
            config: Configuration avec 'max_requests' et 'window_seconds'
                    (défaut: 100 requêtes par 60 secondes)
        """
        super().__init__(provider, config)
        self.max_requests = self._provider_config.get("max_requests", 100)
        self.window_seconds = self._provider_config.get("window_seconds", 60)
        self._request_times = deque()  # File des timestamps des requêtes
    
    def _clean_old_requests(self):
        """
        Nettoie les timestamps de requêtes qui sont hors de la fenêtre.
        """
        current_time = time.time()
        # Garder seulement les requêtes dans la fenêtre
        while self._request_times and (current_time - self._request_times[0]) > self.window_seconds:
            self._request_times.popleft()
    
    def _wait_if_needed(self):
        """
        Attend si nécessaire pour respecter le rate limit.
        """
        self._clean_old_requests()
        
        # Si on a atteint la limite, attendre
        if len(self._request_times) >= self.max_requests:
            # Calculer le temps à attendre (temps de la plus ancienne requête + fenêtre)
            oldest_request_time = self._request_times[0]
            wait_time = self.window_seconds - (time.time() - oldest_request_time) + 0.1  # +0.1 pour sécurité
            
            if wait_time > 0:
                logger.warning(f"Rate limit atteint pour {self._provider.name}, attente de {wait_time:.2f}s")
                time.sleep(wait_time)
                self._clean_old_requests()
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche avec rate limiting.
        
        Attend automatiquement si nécessaire pour respecter les limites.
        """
        # Vérifier et attendre si nécessaire
        self._wait_if_needed()
        
        # Enregistrer le timestamp de la requête
        self._request_times.append(time.time())
        
        # Appeler le provider
        return self._provider.search(query, limit=limit, since=since, until=until)
    
    def get_rate_limit_stats(self):
        """
        Retourne des statistiques sur le rate limiting.
        
        Returns:
            Dictionnaire avec le nombre de requêtes dans la fenêtre
        """
        self._clean_old_requests()
        return {
            "requests_in_window": len(self._request_times),
            "max_requests": self.max_requests,
            "window_seconds": self.window_seconds,
            "remaining": max(0, self.max_requests - len(self._request_times))
        }

