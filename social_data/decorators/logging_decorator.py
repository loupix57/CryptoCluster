"""
Decorator pour ajouter un logging détaillé aux providers
Log toutes les requêtes avec timing et statistiques
"""

import time
import logging
from social_data.decorators.base_decorator import BaseProviderDecorator

logger = logging.getLogger(__name__)


class LoggingDecorator(BaseProviderDecorator):
    """
    Decorator qui ajoute un logging détaillé aux providers.
    
    Log toutes les requêtes avec :
    - Temps d'exécution
    - Nombre de résultats
    - Erreurs éventuelles
    """
    
    def __init__(self, provider, config=None):
        """
        Initialise le decorator de logging.
        
        Args:
            provider: Provider à envelopper
            config: Configuration avec 'log_level' (défaut: 'INFO')
        """
        super().__init__(provider, config)
        self.log_level = self._provider_config.get("log_level", "INFO").upper()
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche avec logging détaillé.
        """
        start_time = time.time()
        
        try:
            logger.info(f"Recherche '{query}' sur {self._provider.name} (limit={limit})")
            
            # Appeler le provider
            data = self._provider.search(query, limit=limit, since=since, until=until)
            
            # Calculer le temps d'exécution
            elapsed_time = time.time() - start_time
            result_count = len(data) if data else 0
            
            logger.info(
                f"Recherche '{query}' sur {self._provider.name} terminée: "
                f"{result_count} résultats en {elapsed_time:.2f}s"
            )
            
            return data
        
        except Exception as e:
            elapsed_time = time.time() - start_time
            logger.error(
                f"Erreur recherche '{query}' sur {self._provider.name} "
                f"après {elapsed_time:.2f}s: {e}"
            )
            raise

