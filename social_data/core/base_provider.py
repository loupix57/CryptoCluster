"""
Interface de base pour les providers de données sociales
Pattern Strategy pour abstraire les différentes sources de données
"""

from abc import ABC, abstractmethod
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class BaseSocialProvider(ABC):
    """
    Classe abstraite définissant l'interface commune pour tous les providers sociaux.
    
    Chaque provider doit implémenter cette interface pour être compatible
    avec le système de collecte de données sociales.
    """
    
    def __init__(self, name, config=None):
        """
        Initialise un provider.
        
        Args:
            name: Nom du provider (ex: 'twitter', 'reddit', 'articles')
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
    def search(self, query, limit=50, since=None, until=None):
        """
        Recherche des contenus liés à une requête.
        
        Args:
            query: Terme de recherche (ex: 'bitcoin', 'BTC', 'ethereum')
            limit: Nombre maximum de résultats à retourner
            since: Date de début (datetime ou string ISO)
            until: Date de fin (datetime ou string ISO)
        
        Returns:
            Liste de dictionnaires avec les données récupérées
        """
        pass
    
    @abstractmethod
    def get_supported_fields(self):
        """
        Retourne la liste des champs supportés par ce provider.
        
        Returns:
            Liste des noms de champs (ex: ['text', 'author', 'timestamp', 'likes'])
        """
        pass
    
    def close(self):
        """Ferme la connexion au provider."""
        self._initialized = False
    
    def _normalize_timestamp(self, timestamp):
        """
        Normalise un timestamp en format ISO.
        
        Args:
            timestamp: datetime, string ISO, ou timestamp Unix
        
        Returns:
            String ISO format
        """
        if isinstance(timestamp, datetime):
            return timestamp.isoformat()
        elif isinstance(timestamp, str):
            return timestamp
        elif isinstance(timestamp, (int, float)):
            return datetime.fromtimestamp(timestamp).isoformat()
        else:
            return datetime.utcnow().isoformat()

