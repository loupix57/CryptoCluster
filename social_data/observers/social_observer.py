"""
Interface Observer pour les notifications
Pattern Observer pour être notifié des changements
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class SocialObserver(ABC):
    """
    Interface de base pour les observers.
    
    Les observers sont notifiés lorsqu'un événement se produit
    (nouvelle donnée collectée, erreur, etc.).
    """
    
    @abstractmethod
    def on_data_collected(self, source, query, data):
        """
        Appelé lorsqu'une nouvelle donnée est collectée.
        
        Args:
            source: Nom du provider (twitter, reddit, etc.)
            query: Requête qui a généré les données
            data: Données collectées
        """
        pass
    
    @abstractmethod
    def on_error(self, source, query, error):
        """
        Appelé lorsqu'une erreur se produit.
        
        Args:
            source: Nom du provider
            query: Requête qui a échoué
            error: Exception ou message d'erreur
        """
        pass

