"""
Interface abstraite pour modèles ML
Pattern Strategy pour interchanger différents modèles
"""

from abc import ABC, abstractmethod
import logging
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class MLModel(ABC):
    """
    Interface abstraite pour tous les modèles ML.
    
    Cette classe définit le contrat que tous les modèles doivent respecter.
    Utilise le pattern Strategy pour permettre d'interchanger différents modèles.
    """
    
    def __init__(self, model_name: str, model_type: str):
        """
        Initialise un modèle ML.
        
        Args:
            model_name: Nom du modèle (ex: 'price_predictor')
            model_type: Type de modèle ('sklearn', 'xgboost', etc.)
        """
        self.model_name = model_name
        self.model_type = model_type
        self.model = None  # Le modèle concret (sera chargé depuis un fichier)
        self.is_loaded = False
        self.metadata: Dict[str, Any] = {}
    
    @abstractmethod
    def load(self, model_path: str) -> bool:
        """
        Charge un modèle pré-entraîné depuis un fichier.
        
        Args:
            model_path: Chemin vers le fichier du modèle
        
        Returns:
            True si le chargement réussit, False sinon
        """
        pass
    
    @abstractmethod
    def predict(self, features: List[float]) -> float:
        """
        Fait une prédiction avec le modèle.
        
        Args:
            features: Liste de features (valeurs numériques)
        
        Returns:
            Prédiction (valeur numérique)
        """
        pass
    
    @abstractmethod
    def predict_batch(self, features_list: List[List[float]]) -> List[float]:
        """
        Fait plusieurs prédictions en batch.
        
        Args:
            features_list: Liste de listes de features
        
        Returns:
            Liste de prédictions
        """
        pass
    
    def get_metadata(self) -> Dict[str, Any]:
        """
        Récupère les métadonnées du modèle.
        
        Returns:
            Dictionnaire avec les métadonnées (features, version, etc.)
        """
        return self.metadata
    
    def is_model_loaded(self) -> bool:
        """
        Vérifie si le modèle est chargé.
        
        Returns:
            True si le modèle est chargé, False sinon
        """
        return self.is_loaded

