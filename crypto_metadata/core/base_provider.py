"""
Interface de base pour les providers de données
Pattern Strategy pour abstraire les différentes sources de données
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class BaseProvider(ABC):
    """
    Classe abstraite définissant l'interface commune pour tous les providers.
    
    Chaque provider doit implémenter cette interface pour être compatible
    avec le système de collecte de métadonnées.
    """
    
    def __init__(self, name, config=None):
        """
        Initialise un provider.
        
        Args:
            name: Nom du provider (ex: 'coingecko', 'etherscan')
            config: Configuration spécifique au provider (clés API, timeouts, etc.)
        """
        self.name = name
        self.config = config or {}
        self._initialized = False
    
    def initialize(self):
        """
        Initialise la connexion au provider.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        try:
            result = self._do_initialize()
            self._initialized = result
            if result:
                logger.info(f"Provider {self.name} initialisé avec succès")
            return result
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation de {self.name}: {e}")
            self._initialized = False
            return False
    
    @abstractmethod
    def _do_initialize(self):
        """
        Implémentation spécifique de l'initialisation.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        pass
    
    @property
    def is_initialized(self):
        """Vérifie si le provider est initialisé."""
        return self._initialized
    
    @abstractmethod
    def fetch_metadata(self, symbol):
        """
        Récupère les métadonnées pour un symbole donné.
        
        Args:
            symbol: Symbole de la crypto (ex: 'BTC', 'ETH', 'bitcoin', 'ethereum')
        
        Returns:
            Dictionnaire avec les métadonnées récupérées
        """
        pass
    
    @abstractmethod
    def get_supported_fields(self):
        """
        Retourne la liste des champs supportés par ce provider.
        
        Returns:
            Liste des noms de champs (ex: ['market_cap', 'price', 'volume'])
        """
        pass
    
    def close(self):
        """Ferme la connexion au provider."""
        self._initialized = False

