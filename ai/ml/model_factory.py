"""
Factory pour créer des instances de modèles ML
Pattern Factory pour centraliser la création
"""

import logging
from typing import Optional
from .base_model import MLModel
from .models.sklearn_model import SklearnModel
from .models.xgboost_model import XGBoostModel

logger = logging.getLogger(__name__)


class ModelFactory:
    """
    Factory pour créer des instances de modèles ML.
    
    Cette classe centralise la création de modèles pour éviter de dupliquer
    le code de création. Utilise le pattern Factory.
    """
    
    @staticmethod
    def create(model_name: str, model_type: str) -> Optional[MLModel]:
        """
        Crée une instance de modèle ML.
        
        Args:
            model_name: Nom du modèle (ex: 'price_predictor')
            model_type: Type de modèle ('sklearn', 'xgboost')
        
        Returns:
            Instance de MLModel ou None si type non supporté
        """
        model_type = model_type.lower()
        
        if model_type == 'sklearn':
            return SklearnModel(model_name, model_type)
        elif model_type == 'xgboost':
            return XGBoostModel(model_name, model_type)
        else:
            logger.error(f"Type de modèle non supporté: {model_type}")
            return None
    
    @staticmethod
    def get_supported_types() -> list:
        """
        Retourne la liste des types de modèles supportés.
        
        Returns:
            Liste des types de modèles supportés
        """
        return ['sklearn', 'xgboost']

