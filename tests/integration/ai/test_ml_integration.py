"""
Tests d'intégration pour le module ML
"""

import pytest
from unittest.mock import Mock, patch
from ai.ml.model_loader import ModelLoader
from ai.ml.model_factory import ModelFactory
from ai.ml.inference.price_inference import PriceInference
from ai.ml.inference.pattern_inference import PatternInference


class TestMLIntegration:
    """
    Tests d'intégration pour le système ML.
    """
    
    @pytest.fixture
    def mock_model(self):
        """
        Crée un modèle mock pour les tests d'intégration.
        """
        model = Mock()
        model.model_name = "test_model"
        model.model_type = "sklearn"
        model.is_model_loaded.return_value = True
        model.predict.return_value = 105.0
        return model
    
    def test_model_loading_and_inference(self, mock_model):
        """
        Test l'intégration complète : chargement de modèle + inference.
        """
        with patch('ai.ml.model_loader.SklearnModel') as mock_sklearn:
            with patch('os.path.exists') as mock_exists:
                mock_exists.return_value = True
                mock_sklearn.return_value = mock_model
                mock_model.load.return_value = True
                mock_model.is_loaded = True
                
                # Charger le modèle
                model = ModelLoader.load("test_model.pkl", model_type="sklearn")
                
                assert model is not None
                assert hasattr(model, 'is_model_loaded') or model.is_loaded
            
            # Créer un pipeline d'inference
            inference = PriceInference(model)
            
            # Faire une prédiction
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
    
    def test_feature_extraction_and_inference(self):
        """
        Test l'intégration : extraction de features + inference.
        """
        from ai.ml.features.feature_extractor import FeatureExtractor
        
        # Extraire les features
        ohlcv_data = [
            [1000, 100.0, 105.0, 95.0, 102.0, 1000.0],
            [2000, 102.0, 108.0, 100.0, 106.0, 1200.0]
        ]
        
        features_df = FeatureExtractor.extract_from_ohlcv(ohlcv_data)
        
        assert features_df is not None
        assert len(features_df) > 0
        assert 'rsi' in features_df.columns
    
    def test_model_factory_and_loader_integration(self):
        """
        Test l'intégration entre ModelFactory et ModelLoader.
        """
        # Créer un modèle avec la factory
        model = ModelFactory.create("test", "sklearn")
        
        assert model is not None
        assert model.model_type == "sklearn"
        
        # Le modèle devrait être compatible avec ModelLoader
        assert hasattr(model, 'load')
        assert hasattr(model, 'predict')

