"""
Classe de base pour les decorators
Pattern Decorator pour envelopper les providers avec des fonctionnalités supplémentaires
"""

import logging
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class BaseProviderDecorator(BaseSocialProvider):
    """
    Classe de base pour tous les decorators de providers.
    
    Un decorator enveloppe un provider et ajoute des fonctionnalités
    sans modifier le code du provider original.
    """
    
    def __init__(self, provider, config=None):
        """
        Initialise le decorator avec un provider à envelopper.
        
        Args:
            provider: Instance de BaseSocialProvider à envelopper
            config: Configuration spécifique au decorator
        """
        # Appeler le parent avec le nom du provider enveloppé
        super().__init__(provider.name, config or {})
        self._provider = provider
        self._provider_config = config or {}
    
    def _do_initialize(self):
        """Initialise le provider enveloppé."""
        return self._provider.initialize()
    
    @property
    def is_initialized(self):
        """Vérifie si le provider enveloppé est initialisé."""
        return self._provider.is_initialized
    
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche via le provider enveloppé.
        
        Les decorators enfants peuvent surcharger cette méthode
        pour ajouter des fonctionnalités (cache, retry, etc.).
        """
        return self._provider.search(query, limit=limit, since=since, until=until)
    
    def get_supported_fields(self):
        """Retourne les champs supportés par le provider enveloppé."""
        return self._provider.get_supported_fields()
    
    def close(self):
        """Ferme le provider enveloppé."""
        self._provider.close()

