"""
Interface de base pour les repositories
Pattern Repository pour abstraire la couche de stockage
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class SocialRepository(ABC):
    """
    Interface de base pour les repositories de données sociales.
    
    Permet d'abstraire la couche de stockage et de changer
    facilement d'implémentation (mémoire, Redis, base de données, etc.).
    """
    
    @abstractmethod
    def save(self, key, data):
        """
        Sauvegarde des données.
        
        Args:
            key: Clé unique pour identifier les données
            data: Données à sauvegarder
        """
        pass
    
    @abstractmethod
    def get(self, key):
        """
        Récupère des données.
        
        Args:
            key: Clé unique
        
        Returns:
            Données ou None si non trouvé
        """
        pass
    
    @abstractmethod
    def delete(self, key):
        """
        Supprime des données.
        
        Args:
            key: Clé unique
        """
        pass
    
    @abstractmethod
    def exists(self, key):
        """
        Vérifie si des données existent.
        
        Args:
            key: Clé unique
        
        Returns:
            True si existe, False sinon
        """
        pass
    
    @abstractmethod
    def list_keys(self, pattern=None):
        """
        Liste les clés disponibles.
        
        Args:
            pattern: Pattern de recherche (optionnel)
        
        Returns:
            Liste des clés
        """
        pass

