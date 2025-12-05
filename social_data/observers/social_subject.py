"""
Subject pour gérer les observers
Pattern Observer pour notifier les changements
"""

import logging
from typing import List
from social_data.observers.social_observer import SocialObserver

logger = logging.getLogger(__name__)


class SocialSubject:
    """
    Subject qui gère une liste d'observers et les notifie.
    
    Permet d'ajouter/supprimer des observers et de les notifier
    lorsqu'un événement se produit.
    """
    
    def __init__(self):
        """Initialise le subject avec une liste vide d'observers."""
        self._observers = []
        logger.debug("SocialSubject initialisé")
    
    def attach(self, observer: SocialObserver):
        """
        Ajoute un observer.
        
        Args:
            observer: Instance de SocialObserver
        """
        if observer not in self._observers:
            self._observers.append(observer)
            logger.debug(f"Observer attaché: {type(observer).__name__}")
    
    def detach(self, observer: SocialObserver):
        """
        Retire un observer.
        
        Args:
            observer: Instance de SocialObserver
        """
        if observer in self._observers:
            self._observers.remove(observer)
            logger.debug(f"Observer détaché: {type(observer).__name__}")
    
    def notify_data_collected(self, source, query, data):
        """
        Notifie tous les observers qu'une donnée a été collectée.
        
        Args:
            source: Nom du provider
            query: Requête
            data: Données collectées
        """
        for observer in self._observers:
            try:
                observer.on_data_collected(source, query, data)
            except Exception as e:
                logger.error(f"Erreur lors de la notification à {type(observer).__name__}: {e}")
    
    def notify_error(self, source, query, error):
        """
        Notifie tous les observers qu'une erreur s'est produite.
        
        Args:
            source: Nom du provider
            query: Requête
            error: Exception ou message d'erreur
        """
        for observer in self._observers:
            try:
                observer.on_error(source, query, error)
            except Exception as e:
                logger.error(f"Erreur lors de la notification d'erreur à {type(observer).__name__}: {e}")
    
    def get_observers_count(self):
        """Retourne le nombre d'observers attachés."""
        return len(self._observers)

