"""
Tests unitaires pour les modèles ML
"""

import pytest
import numpy as np
from unittest.mock import Mock, patch
from ai.ml.base_model import MLModel
from ai.ml.models.sklearn_model import SklearnModel
from ai.ml.models.xgboost_model import XGBoostModel
from ai.ml.model_loader import ModelLoader
from ai.ml.model_factory import ModelFactory


class TestMLModel:
    """
    Tests pour l'interface MLModel.
    """
    
    def test_model_initialization(self):
        """
        Test l'initialisation d'un modèle.
        """
        model = SklearnModel("test_model", "sklearn")
        
        assert model.model_name == "test_model"
        assert model.model_type == "sklearn"
        assert model.is_loaded is False
        assert model.model is None
    
    def test_model_not_loaded_error(self):
        """
        Test qu'une erreur est levée si le modèle n'est pas chargé.
        """
        model = SklearnModel("test_model", "sklearn")
        
        with pytest.raises(RuntimeError):
            model.predict([1.0, 2.0, 3.0])


class TestSklearnModel:
    """
    Tests pour SklearnModel.
    """
    
    @patch('joblib.load')
    @patch('os.path.exists')
    def test_load_model(self, mock_exists, mock_load):
        """
        Test le chargement d'un modèle scikit-learn.
        """
        # Mock du modèle
        mock_model = Mock()
        mock_model.predict.return_value = np.array([100.0])
        mock_load.return_value = mock_model
        mock_exists.return_value = True
        
        model = SklearnModel("test", "sklearn")
        result = model.load("test_model.pkl")
        
        assert result is True
        assert model.is_loaded is True
    
    def test_predict(self):
        """
        Test la prédiction avec un modèle scikit-learn.
        """
        model = SklearnModel("test", "sklearn")
        
        # Mock du modèle chargé
        mock_model = Mock()
        mock_model.predict.return_value = np.array([100.0])
        model.model = mock_model
        model.is_loaded = True
        
        result = model.predict([1.0, 2.0, 3.0])
        
        assert result == 100.0
        mock_model.predict.assert_called_once()
    
    def test_predict_batch(self):
        """
        Test la prédiction en batch.
        """
        model = SklearnModel("test", "sklearn")
        
        # Mock du modèle
        mock_model = Mock()
        mock_model.predict.return_value = np.array([100.0, 110.0, 120.0])
        model.model = mock_model
        model.is_loaded = True
        
        results = model.predict_batch([
            [1.0, 2.0, 3.0],
            [2.0, 3.0, 4.0],
            [3.0, 4.0, 5.0]
        ])
        
        assert len(results) == 3
        assert results == [100.0, 110.0, 120.0]


class TestXGBoostModel:
    """
    Tests pour XGBoostModel.
    """
    
    @patch('joblib.load')
    @patch('os.path.exists')
    def test_load_model(self, mock_exists, mock_load):
        """
        Test le chargement d'un modèle XGBoost.
        """
        mock_model = Mock()
        mock_model.predict.return_value = np.array([100.0])
        mock_load.return_value = mock_model
        mock_exists.return_value = True
        
        model = XGBoostModel("test", "xgboost")
        result = model.load("test_model.pkl")
        
        assert result is True
        assert model.is_loaded is True
    
    def test_predict(self):
        """
        Test la prédiction avec un modèle XGBoost.
        """
        model = XGBoostModel("test", "xgboost")
        
        mock_model = Mock()
        mock_model.predict.return_value = np.array([100.0])
        model.model = mock_model
        model.is_loaded = True
        
        with patch('numpy.array') as mock_array:
            mock_array.return_value.reshape.return_value = np.array([[1.0, 2.0, 3.0]])
            result = model.predict([1.0, 2.0, 3.0])
            
            assert result == 100.0


class TestModelLoader:
    """
    Tests pour ModelLoader.
    """
    
    @patch('ai.ml.model_loader.SklearnModel')
    @patch('os.path.exists')
    def test_load_sklearn_model(self, mock_exists, mock_sklearn_class):
        """
        Test le chargement d'un modèle scikit-learn.
        """
        mock_exists.return_value = True
        mock_model = Mock()
        mock_model.load.return_value = True
        mock_model.is_loaded = True
        mock_sklearn_class.return_value = mock_model
        
        model = ModelLoader.load("test_model.pkl", model_type="sklearn")
        
        assert model is not None
        mock_model.load.assert_called_once_with("test_model.pkl")
    
    @patch('ai.ml.model_loader.XGBoostModel')
    @patch('os.path.exists')
    def test_load_xgboost_model(self, mock_exists, mock_xgb_class):
        """
        Test le chargement d'un modèle XGBoost.
        """
        mock_exists.return_value = True
        mock_model = Mock()
        mock_model.load.return_value = True
        mock_model.is_loaded = True
        mock_xgb_class.return_value = mock_model
        
        model = ModelLoader.load("test_model.pkl", model_type="xgboost")
        
        assert model is not None
    
    def test_load_nonexistent_file(self):
        """
        Test le chargement d'un fichier inexistant.
        """
        model = ModelLoader.load("nonexistent.pkl")
        
        assert model is None


class TestModelFactory:
    """
    Tests pour ModelFactory.
    """
    
    def test_create_sklearn_model(self):
        """
        Test la création d'un modèle scikit-learn.
        """
        model = ModelFactory.create("test", "sklearn")
        
        assert model is not None
        assert isinstance(model, SklearnModel)
        assert model.model_name == "test"
        assert model.model_type == "sklearn"
    
    def test_create_xgboost_model(self):
        """
        Test la création d'un modèle XGBoost.
        """
        model = ModelFactory.create("test", "xgboost")
        
        assert model is not None
        assert isinstance(model, XGBoostModel)
        assert model.model_type == "xgboost"
    
    def test_create_unknown_type(self):
        """
        Test qu'un type inconnu retourne None.
        """
        model = ModelFactory.create("test", "unknown")
        
        assert model is None
    
    def test_get_supported_types(self):
        """
        Test la récupération des types supportés.
        """
        types = ModelFactory.get_supported_types()
        
        assert isinstance(types, list)
        assert 'sklearn' in types
        assert 'xgboost' in types

