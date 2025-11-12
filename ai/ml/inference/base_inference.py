"""
Pipeline d'inference de base (Template Method Pattern)
"""

from abc import ABC, abstractmethod
import logging
from typing import Any, Dict, List, Optional
from ..base_model import MLModel

logger = logging.getLogger(__name__)


class BaseInference(ABC):
    """
    Pipeline d'inference de base utilisant le Template Method Pattern.
    
    Cette classe définit le squelette du processus d'inference :
    1. Préparation des features
    2. Prédiction
    3. Post-traitement
    4. Formatage des résultats
    
    Les sous-classes implémentent les étapes spécifiques.
    """
    
    def __init__(self, model: MLModel):
        """
        Initialise le pipeline d'inference.
        
        Args:
            model: Modèle ML à utiliser pour l'inference
        """
        self.model = model
        if not model.is_model_loaded():
            raise RuntimeError("Le modèle doit être chargé avant de créer un pipeline d'inference")
    
    def predict(self, raw_data: Any) -> Dict[str, Any]:
        """
        Fait une prédiction complète (Template Method).
        
        Ceci est la méthode template qui définit le processus complet.
        
        Args:
            raw_data: Données brutes (format dépend du type d'inference)
        
        Returns:
            Dictionnaire avec les résultats de la prédiction
        """
        try:
            # 1. Préparation des features
            features = self._prepare_features(raw_data)
            
            # 2. Validation des features
            if not self._validate_features(features):
                return {
                    'success': False,
                    'error': 'Features invalides'
                }
            
            # 3. Prédiction
            prediction = self._make_prediction(features)
            
            # 4. Post-traitement
            processed_prediction = self._post_process(prediction, raw_data)
            
            # 5. Formatage des résultats
            result = self._format_result(processed_prediction, raw_data)
            
            return result
            
        except Exception as e:
            logger.error(f"Erreur lors de l'inference: {e}")
            return {
                'success': False,
                'error': str(e)
            }
    
    @abstractmethod
    def _prepare_features(self, raw_data: Any) -> List[float]:
        """
        Prépare les features depuis les données brutes.
        
        Args:
            raw_data: Données brutes
        
        Returns:
            Liste de features (valeurs numériques)
        """
        pass
    
    def _validate_features(self, features: List[float]) -> bool:
        """
        Valide les features.
        
        Args:
            features: Liste de features
        
        Returns:
            True si les features sont valides, False sinon
        """
        if not features:
            return False
        
        # Vérifier qu'il n'y a pas de valeurs NaN ou infinies
        import math
        for feature in features:
            if math.isnan(feature) or math.isinf(feature):
                return False
        
        return True
    
    def _make_prediction(self, features: List[float]) -> float:
        """
        Fait la prédiction avec le modèle.
        
        Args:
            features: Liste de features
        
        Returns:
            Prédiction
        """
        return self.model.predict(features)
    
    def _post_process(self, prediction: float, raw_data: Any) -> float:
        """
        Post-traite la prédiction (normalisation, seuillage, etc.).
        
        Args:
            prediction: Prédiction brute
            raw_data: Données brutes originales
        
        Returns:
            Prédiction post-traitée
        """
        # Par défaut, retourner la prédiction telle quelle
        # Les sous-classes peuvent surcharger cette méthode
        return prediction
    
    def _format_result(self, prediction: float, raw_data: Any) -> Dict[str, Any]:
        """
        Formate les résultats de la prédiction.
        
        Args:
            prediction: Prédiction post-traitée
            raw_data: Données brutes originales
        
        Returns:
            Dictionnaire avec les résultats formatés
        """
        return {
            'success': True,
            'prediction': prediction,
            'model_name': self.model.model_name,
            'model_type': self.model.model_type
        }

