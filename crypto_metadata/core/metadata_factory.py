"""
Factory pour créer les providers de métadonnées
Pattern Factory pour centraliser la création des providers
"""

import logging
from crypto_metadata.core.base_provider import BaseProvider
from crypto_metadata.providers.coingecko_provider import CoinGeckoProvider
from crypto_metadata.providers.etherscan_provider import EtherscanProvider
from crypto_metadata.providers.patent_provider import PatentProvider
from crypto_metadata.providers.relationships_provider import RelationshipsProvider

logger = logging.getLogger(__name__)


class MetadataFactory:
    """
    Factory pour créer et gérer les providers de métadonnées.
    
    Cette classe centralise la création des providers et permet
    de les configurer de manière cohérente.
    """
    
    # Mapping des noms de providers vers leurs classes
    PROVIDER_CLASSES = {
        "coingecko": CoinGeckoProvider,
        "etherscan": EtherscanProvider,
        "patent": PatentProvider,
        "relationships": RelationshipsProvider,
    }
    
    @classmethod
    def create_provider(cls, provider_name, config=None):
        """
        Crée un provider de métadonnées.
        
        Args:
            provider_name: Nom du provider (ex: 'coingecko', 'etherscan', 'patent')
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
                    Ex: {"coingecko": {"api_key": "..."}, "etherscan": {"api_key": "..."}}
        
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
            provider_class: Classe du provider (doit hériter de BaseProvider)
        """
        if not issubclass(provider_class, BaseProvider):
            raise ValueError(f"La classe {provider_class} doit hériter de BaseProvider")
        
        cls.PROVIDER_CLASSES[name.lower()] = provider_class
        logger.info(f"Provider '{name}' enregistré")

