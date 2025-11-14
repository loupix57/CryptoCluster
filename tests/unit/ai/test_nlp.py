"""
Tests unitaires pour le module NLP
"""

import pytest
from unittest.mock import Mock, patch
from ai.nlp.sentiment_analyzer import SentimentAnalyzer


class TestSentimentAnalyzer:
    """
    Tests pour SentimentAnalyzer.
    """
    
    @patch('vaderSentiment.vaderSentiment.SentimentIntensityAnalyzer')
    def test_initialization(self, mock_vader):
        """
        Test l'initialisation de l'analyseur de sentiment.
        """
        mock_analyzer = Mock()
        mock_vader.return_value = mock_analyzer
        
        analyzer = SentimentAnalyzer()
        result = analyzer.initialize()
        
        assert result is True
        assert analyzer.is_initialized is True
        assert analyzer.analyzer is not None
    
    def test_analyze_positive_text(self):
        """
        Test l'analyse d'un texte positif.
        """
        analyzer = SentimentAnalyzer()
        
        # Mock de VADER
        mock_analyzer = Mock()
        mock_analyzer.polarity_scores.return_value = {
            'compound': 0.8,
            'pos': 0.7,
            'neu': 0.2,
            'neg': 0.1
        }
        analyzer.analyzer = mock_analyzer
        analyzer.is_initialized = True
        
        result = analyzer.analyze("Bitcoin is going to the moon! 🚀")
        
        assert result['success'] is True
        assert result['sentiment'] == 'positive'
        assert result['compound'] == 0.8
    
    def test_analyze_negative_text(self):
        """
        Test l'analyse d'un texte négatif.
        """
        analyzer = SentimentAnalyzer()
        
        mock_analyzer = Mock()
        mock_analyzer.polarity_scores.return_value = {
            'compound': -0.7,
            'pos': 0.1,
            'neu': 0.2,
            'neg': 0.7
        }
        analyzer.analyzer = mock_analyzer
        analyzer.is_initialized = True
        
        result = analyzer.analyze("Bitcoin is crashing! 😱")
        
        assert result['success'] is True
        assert result['sentiment'] == 'negative'
        assert result['compound'] == -0.7
    
    def test_analyze_neutral_text(self):
        """
        Test l'analyse d'un texte neutre.
        """
        analyzer = SentimentAnalyzer()
        
        mock_analyzer = Mock()
        mock_analyzer.polarity_scores.return_value = {
            'compound': 0.0,
            'pos': 0.3,
            'neu': 0.5,
            'neg': 0.2
        }
        analyzer.analyzer = mock_analyzer
        analyzer.is_initialized = True
        
        result = analyzer.analyze("Bitcoin price is stable.")
        
        assert result['success'] is True
        assert result['sentiment'] == 'neutral'
    
    def test_analyze_batch(self):
        """
        Test l'analyse en batch.
        """
        analyzer = SentimentAnalyzer()
        
        mock_analyzer = Mock()
        mock_analyzer.polarity_scores.side_effect = [
            {'compound': 0.8, 'pos': 0.7, 'neu': 0.2, 'neg': 0.1},
            {'compound': -0.5, 'pos': 0.1, 'neu': 0.3, 'neg': 0.6}
        ]
        analyzer.analyzer = mock_analyzer
        analyzer.is_initialized = True
        
        texts = ["Bitcoin is great!", "Bitcoin is bad!"]
        results = analyzer.analyze_batch(texts)
        
        assert len(results) == 2
        assert results[0]['sentiment'] == 'positive'
        assert results[1]['sentiment'] == 'negative'
    
    def test_not_initialized_error(self):
        """
        Test qu'une erreur est levée si l'analyseur n'est pas initialisé.
        """
        analyzer = SentimentAnalyzer()
        analyzer.is_initialized = False
        
        with pytest.raises(RuntimeError):
            analyzer.analyze("Test text")

