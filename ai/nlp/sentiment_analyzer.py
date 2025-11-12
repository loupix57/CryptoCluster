"""
Analyseur de sentiment (léger pour Raspberry Pi)
Utilise VADER (pas d'entraînement nécessaire)
"""

import logging
from typing import Any, Dict, List
from .base_analyzer import BaseAnalyzer

logger = logging.getLogger(__name__)


class SentimentAnalyzer(BaseAnalyzer):
    """
    Analyseur de sentiment utilisant VADER.
    
    VADER (Valence Aware Dictionary and sEntiment Reasoner) est un analyseur
    de sentiment léger qui ne nécessite pas d'entraînement. Parfait pour
    Raspberry Pi 3B+.
    """
    
    def __init__(self, analyzer_name: str = 'sentiment_analyzer'):
        """
        Initialise l'analyseur de sentiment.
        
        Args:
            analyzer_name: Nom de l'analyseur
        """
        super().__init__(analyzer_name)
        self.analyzer = None
    
    def initialize(self) -> bool:
        """
        Initialise l'analyseur VADER.
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
            self.analyzer = SentimentIntensityAnalyzer()
            self.is_initialized = True
            logger.info("Analyseur de sentiment VADER initialisé")
            return True
        except ImportError:
            logger.error("VADER n'est pas installé. Installez-le avec: pip install vaderSentiment")
            self.is_initialized = False
            return False
        except Exception as e:
            logger.error(f"Erreur lors de l'initialisation de l'analyseur de sentiment: {e}")
            self.is_initialized = False
            return False
    
    def analyze(self, text: str) -> Dict[str, Any]:
        """
        Analyse le sentiment d'un texte.
        
        Args:
            text: Texte à analyser
        
        Returns:
            Dictionnaire avec les résultats de l'analyse
        """
        if not self.is_initialized or self.analyzer is None:
            raise RuntimeError("L'analyseur de sentiment n'est pas initialisé")
        
        try:
            # Analyser le sentiment avec VADER
            scores = self.analyzer.polarity_scores(text)
            
            # Déterminer le sentiment global
            compound = scores['compound']
            if compound >= 0.05:
                sentiment = 'positive'
            elif compound <= -0.05:
                sentiment = 'negative'
            else:
                sentiment = 'neutral'
            
            return {
                'success': True,
                'text': text,
                'sentiment': sentiment,
                'compound': compound,
                'positive': scores['pos'],
                'neutral': scores['neu'],
                'negative': scores['neg']
            }
            
        except Exception as e:
            logger.error(f"Erreur lors de l'analyse de sentiment: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def analyze_batch(self, texts: List[str]) -> List[Dict[str, Any]]:
        """
        Analyse le sentiment de plusieurs textes en batch.
        
        Args:
            texts: Liste de textes à analyser
        
        Returns:
            Liste de dictionnaires avec les résultats
        """
        if not self.is_initialized or self.analyzer is None:
            raise RuntimeError("L'analyseur de sentiment n'est pas initialisé")
        
        results = []
        for text in texts:
            result = self.analyze(text)
            results.append(result)
        
        return results

