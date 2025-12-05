"""
Decorator pour ajouter la logique de retry aux providers
Réessaie automatiquement en cas d'erreur
"""

import time
import logging
from social_data.decorators.base_decorator import BaseProviderDecorator

logger = logging.getLogger(__name__)


class RetryDecorator(BaseProviderDecorator):
    """
    Decorator qui ajoute la logique de retry aux providers.
    
    Réessaie automatiquement les requêtes en cas d'erreur,
    avec un délai exponentiel entre les tentatives.
    """
    
    def __init__(self, provider, config=None):
        """
        Initialise le decorator de retry.
        
        Args:
            provider: Provider à envelopper
            config: Configuration avec 'max_retries' (défaut: 3)
                    et 'retry_delay' (défaut: 1 seconde)
        """
        super().__init__(provider, config)
        self.max_retries = self._provider_config.get("max_retries", 3)
        self.retry_delay = self._provider_config.get("retry_delay", 1)
        self.exponential_backoff = self._provider_config.get("exponential_backoff", True)
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche avec retry automatique.
        
        Réessaie en cas d'erreur avec un délai exponentiel.
        """
        last_exception = None
        
        for attempt in range(self.max_retries + 1):
            try:
                # Essayer la requête
                return self._provider.search(query, limit=limit, since=since, until=until)
            
            except Exception as e:
                last_exception = e
                
                # Si c'est la dernière tentative, lever l'exception
                if attempt >= self.max_retries:
                    logger.error(f"Échec après {self.max_retries + 1} tentatives pour '{query}' sur {self._provider.name}: {e}")
                    raise
                
                # Calculer le délai d'attente
                if self.exponential_backoff:
                    delay = self.retry_delay * (2 ** attempt)  # Exponentiel: 1s, 2s, 4s, ...
                else:
                    delay = self.retry_delay  # Fixe
                
                logger.warning(f"Tentative {attempt + 1}/{self.max_retries + 1} échouée pour '{query}' sur {self._provider.name}, nouvelle tentative dans {delay}s")
                time.sleep(delay)
        
        # Ne devrait jamais arriver ici, mais au cas où
        if last_exception:
            raise last_exception
        
        return []

