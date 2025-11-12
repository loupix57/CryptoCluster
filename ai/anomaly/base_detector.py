"""
Interface abstraite pour détecteurs d'anomalies
Pattern Strategy pour interchanger différents détecteurs
"""

from abc import ABC, abstractmethod
import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class AnomalyDetector(ABC):
    """
    Interface abstraite pour tous les détecteurs d'anomalies.
    
    Cette classe définit le contrat que tous les détecteurs doivent respecter.
    Utilise le pattern Strategy pour permettre d'interchanger différents détecteurs.
    """
    
    def __init__(self, detector_name: str):
        """
        Initialise un détecteur d'anomalies.
        
        Args:
            detector_name: Nom du détecteur (ex: 'statistical_detector')
        """
        self.detector_name = detector_name
        self.is_initialized = False
    
    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialise le détecteur (charge les modèles, etc.).
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        pass
    
    @abstractmethod
    def detect(self, value: float, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Détecte si une valeur est une anomalie.
        
        Args:
            value: Valeur à vérifier
            context: Contexte supplémentaire (historique, etc.)
        
        Returns:
            Dictionnaire avec les résultats de la détection
        """
        pass
    
    @abstractmethod
    def detect_batch(self, values: List[float], context: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        """
        Détecte les anomalies dans une liste de valeurs.
        
        Args:
            values: Liste de valeurs à vérifier
            context: Contexte supplémentaire
        
        Returns:
            Liste de dictionnaires avec les résultats
        """
        pass

