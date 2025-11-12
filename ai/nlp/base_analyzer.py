"""
Interface abstraite pour analyseurs NLP
Pattern Strategy pour interchanger différents analyseurs
"""

from abc import ABC, abstractmethod
import logging
from typing import Any, Dict, List

logger = logging.getLogger(__name__)


class BaseAnalyzer(ABC):
    """
    Interface abstraite pour tous les analyseurs NLP.
    
    Cette classe définit le contrat que tous les analyseurs doivent respecter.
    Utilise le pattern Strategy pour permettre d'interchanger différents analyseurs.
    """
    
    def __init__(self, analyzer_name: str):
        """
        Initialise un analyseur NLP.
        
        Args:
            analyzer_name: Nom de l'analyseur (ex: 'sentiment_analyzer')
        """
        self.analyzer_name = analyzer_name
        self.is_initialized = False
    
    @abstractmethod
    def initialize(self) -> bool:
        """
        Initialise l'analyseur (charge les modèles, etc.).
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        pass
    
    @abstractmethod
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Analyse un texte.
        
        Args:
            text: Texte à analyser
        
        Returns:
            Dictionnaire avec les résultats de l'analyse
        """
        pass
    
    @abstractmethod
    def analyze_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        """
        Analyse plusieurs textes en batch.
        
        Args:
            texts: Liste de textes à analyser
        
        Returns:
            Liste de dictionnaires avec les résultats
        """
        pass

