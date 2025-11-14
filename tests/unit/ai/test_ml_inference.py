"""
Tests unitaires pour les pipelines d'inference
"""

import pytest
from unittest.mock import Mock
from ai.ml.inference.price_inference import PriceInference
from ai.ml.inference.pattern_inference import PatternInference
from ai.ml.models.sklearn_model import SklearnModel


class TestPriceInference:
    """
    Tests pour PriceInference.
    """
    
    @pytest.fixture
    def mock_model(self):
        """
        Crée un modèle mock pour les tests.
        """
        model = Mock(spec=SklearnModel)
        model.model_name = "test_model"
        model.model_type = "sklearn"
        model.is_model_loaded.return_value = True
        model.predict.return_value = 105.0
        return model
    
    def test_price_inference_initialization(self, mock_model):
        """
        Test l'initialisation du pipeline d'inference de prix.
        """
        inference = PriceInference(mock_model)
        
        assert inference.model == mock_model
    
    def test_predict_with_valid_data(self, mock_model):
        """
        Test la prédiction avec des données valides.
        """
        inference = PriceInference(mock_model)
        
        data = {
            'ohlcv': [100.0, 105.0, 95.0, 102.0, 1000.0],
            'indicators': {
                'rsi': 55.0,
                'macd': [100.0, 50.0, 50.0],
                'sma_20': 100.0,
                'sma_50': 98.0,
                'bb_upper': 110.0,
                'bb_lower': 90.0
            }
        }
        
        result = inference.predict(data)
        
        assert result['success'] is True
        assert 'prediction' in result
        assert result['current_price'] == 102.0
        assert result['predicted_price'] == 105.0
        assert 'price_change_pct' in result
    
    def test_predict_with_invalid_data(self, mock_model):
        """
        Test la prédiction avec des données invalides.
        """
        inference = PriceInference(mock_model)
        
        data = {
            'ohlcv': []  # Données invalides
        }
        
        result = inference.predict(data)
        
        # Devrait gérer l'erreur gracieusement
        assert 'success' in result
    
    def test_prepare_features(self, mock_model):
        """
        Test la préparation des features.
        """
        inference = PriceInference(mock_model)
        
        data = {
            'ohlcv': [100.0, 105.0, 95.0, 102.0, 1000.0],
            'indicators': {
                'rsi': 55.0,
                'macd': [100.0, 50.0, 50.0],
                'sma_20': 100.0,
                'sma_50': 98.0,
                'bb_upper': 110.0,
                'bb_lower': 90.0
            }
        }
        
        features = inference._prepare_features(data)
        
        assert isinstance(features, list)
        assert len(features) > 0
        assert all(isinstance(f, (int, float)) for f in features)


class TestPatternInference:
    """
    Tests pour PatternInference.
    """
    
    @pytest.fixture
    def mock_model(self):
        """
        Crée un modèle mock pour les tests.
        """
        model = Mock(spec=SklearnModel)
        model.model_name = "pattern_model"
        model.model_type = "sklearn"
        model.is_model_loaded.return_value = True
        model.predict.return_value = 0.7  # Probabilité bullish
        return model
    
    def test_pattern_inference_initialization(self, mock_model):
        """
        Test l'initialisation du pipeline d'inference de patterns.
        """
        inference = PatternInference(mock_model)
        
        assert inference.model == mock_model
    
    def test_predict_bullish_pattern(self, mock_model):
        """
        Test la prédiction d'un pattern bullish.
        """
        inference = PatternInference(mock_model)
        
        data = {
            'ohlcv': [100.0, 110.0, 95.0, 108.0, 1000.0]
        }
        
        result = inference.predict(data)
        
        assert result['success'] is True
        assert 'pattern' in result
        assert result['pattern'] in ['bullish', 'bearish', 'neutral']
    
    def test_prepare_features_from_ohlcv(self, mock_model):
        """
        Test la préparation des features depuis OHLCV.
        """
        inference = PatternInference(mock_model)
        
        data = {
            'ohlcv': [100.0, 110.0, 95.0, 108.0, 1000.0]
        }
        
        features = inference._prepare_features(data)
        
        assert isinstance(features, list)
        assert len(features) >= 4  # Au moins open, high, low, close
    
    def test_post_process_prediction(self, mock_model):
        """
        Test le post-traitement de la prédiction.
        """
        inference = PatternInference(mock_model)
        
        # Test avec probabilité > 0.6 (bullish)
        prediction = 0.7
        result = inference._post_process(prediction, {})
        assert result == 'bullish'
        
        # Test avec probabilité < 0.4 (bearish)
        prediction = 0.3
        result = inference._post_process(prediction, {})
        assert result == 'bearish'
        
        # Test avec probabilité entre 0.4 et 0.6 (neutral)
        prediction = 0.5
        result = inference._post_process(prediction, {})
        assert result == 'neutral'

