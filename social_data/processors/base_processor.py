"""
Classe de base pour les processors
Pattern Chain of Responsibility pour traiter les données
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class BaseProcessor(ABC):
    """
    Classe de base pour les processors de données.
    
    Les processors forment une chaîne de responsabilité :
    chaque processor traite les données et les passe au suivant.
    """
    
    def __init__(self, next_processor=None):
        """
        Initialise le processor avec un processor suivant optionnel.
        
        Args:
            next_processor: Processor suivant dans la chaîne
        """
        self._next = next_processor
    
    def set_next(self, processor):
        """
        Définit le processor suivant dans la chaîne.
        
        Args:
            processor: Processor suivant
        """
        self._next = processor
        return processor
    
    def process(self, data):
        """
        Traite les données et passe au processor suivant.
        
        Args:
            data: Liste de dictionnaires à traiter
        
        Returns:
            Données traitées
        """
        # Traiter les données
        processed_data = self._do_process(data)
        
        # Passer au processor suivant si existe
        if self._next:
            return self._next.process(processed_data)
        
        return processed_data
    
    @abstractmethod
    def _do_process(self, data):
        """
        Implémentation spécifique du traitement.
        
        Args:
            data: Liste de dictionnaires à traiter
        
        Returns:
            Données traitées
        """
        pass

