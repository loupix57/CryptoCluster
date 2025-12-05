"""
Factory pour créer les providers de données sociales
Pattern Factory pour centraliser la création des providers
"""

import logging
from social_data.core.base_provider import BaseSocialProvider

logger = logging.getLogger(__name__)


class SocialFactory:
    """
    Factory pour créer et gérer les providers de données sociales.
    
    Cette classe centralise la création des providers et permet
    de les configurer de manière cohérente.
    """
    
    # Mapping des noms de providers vers leurs classes
    # Sera rempli dynamiquement lors de l'import des providers
    PROVIDER_CLASSES = {}
    
    @classmethod
    def create_provider(cls, provider_name, config=None):
        """
        Crée un provider de données sociales.
        
        Args:
            provider_name: Nom du provider (ex: 'twitter', 'reddit', 'articles')
            config: Configuration spécifique au provider
        
        Returns:
            Instance du provider ou None si le provider n'existe pas
        """
        provider_class = cls.PROVIDER_CLASSES.get(provider_name.lower())
        
        if not provider_class:
            logger.error(f"Provider '{provider_name}' non trouvé. Providers disponibles: {list(cls.PROVIDER_CLASSES.keys())}")
            return None
        
        try:
            provider = provider_class(config or {})
            if provider.initialize():
                return provider
            else:
                logger.error(f"Échec de l'initialisation du provider '{provider_name}'")
                return None
        except Exception as e:
            logger.error(f"Erreur création provider '{provider_name}': {e}")
            return None
    
    @classmethod
    def create_all_providers(cls, configs=None):
        """
        Crée tous les providers disponibles.
        
        Args:
            configs: Dictionnaire avec les configurations par provider
                    Ex: {"twitter": {"api_key": "..."}, "reddit": {"client_id": "..."}}
        
        Returns:
            Dictionnaire avec les providers créés (nom -> instance)
        """
        configs = configs or {}
        providers = {}
        
        for provider_name in cls.PROVIDER_CLASSES.keys():
            provider_config = configs.get(provider_name, {})
            provider = cls.create_provider(provider_name, provider_config)
            
            if provider:
                providers[provider_name] = provider
        
        return providers
    
    @classmethod
    def get_available_providers(cls):
        """
        Retourne la liste des providers disponibles.
        
        Returns:
            Liste des noms de providers
        """
        return list(cls.PROVIDER_CLASSES.keys())
    
    @classmethod
    def register_provider(cls, name, provider_class):
        """
        Enregistre un nouveau provider.
        
        Permet d'ajouter des providers personnalisés.
        
        Args:
            name: Nom du provider
            provider_class: Classe du provider (doit hériter de BaseSocialProvider)
        """
        if not issubclass(provider_class, BaseSocialProvider):
            raise ValueError(f"La classe {provider_class} doit hériter de BaseSocialProvider")
        
        cls.PROVIDER_CLASSES[name.lower()] = provider_class
        logger.info(f"Provider '{name}' enregistré")

