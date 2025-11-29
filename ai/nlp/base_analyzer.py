"""
Interface abstraite pour analyseurs NLP
Pattern Strategy pour interchanger différents analyseurs
"""

from abc import ABC, abstractmethod
import logging

logger = logging.getLogger(__name__)


class BaseAnalyzer(ABC):
    """
    Interface abstraite pour tous les analyseurs NLP.
    
    Cette classe définit le contrat que tous les analyseurs doivent respecter.
    Utilise le pattern Strategy pour permettre d'interchanger différents analyseurs.
    """
    
    def __init__(self, analyzer_name):
        """
        Initialise un analyseur NLP.
        
        Args:
            analyzer_name: Nom de l'analyseur (ex: 'sentiment_analyzer')
        """
        self.analyzer_name = analyzer_name
        self.is_initialized = False
    
    @abstractmethod
    def initialize(self):
        """
        Initialise l'analyseur (charge les modèles, etc.).
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        # Doit retourner un booléen
        pass
    
    @abstractmethod
    def analyze(self, text):
        """
        Analyse un texte.
        
        Args:
            text: Texte à analyser
        
        Returns:
            Dictionnaire avec les résultats de l'analyse
        """
        # text: chaîne entrée, résultat: dict
        pass
    
    @abstractmethod
    def analyze_batch(self, texts):
        """
        Analyse plusieurs textes en batch.
        
        Args:
            texts: Liste de textes à analyser
        
        Returns:
            Liste de dictionnaires avec les résultats
        """
        # texts: liste de chaînes, résultat: liste de dicts
        pass

