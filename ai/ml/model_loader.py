"""
Chargeur de modèles ML pré-entraînés
Pattern Factory pour créer des instances de modèles
"""

import logging
import pickle
import joblib
from pathlib import Path
from typing import Optional
from .base_model import MLModel
from .models.sklearn_model import SklearnModel
from .models.xgboost_model import XGBoostModel

logger = logging.getLogger(__name__)


class ModelLoader:
    """
    Chargeur de modèles ML pré-entraînés.
    
    Cette classe charge des modèles depuis des fichiers (pickle, joblib)
    et crée les instances appropriées selon le type de modèle.
    """
    
    @staticmethod
    def load(model_path: str, model_type: Optional[str] = None) -> Optional[MLModel]:
        """
        Charge un modèle pré-entraîné depuis un fichier.
        
        Args:
            model_path: Chemin vers le fichier du modèle
            model_type: Type de modèle ('sklearn', 'xgboost'). Si None, détecte automatiquement
        
        Returns:
            Instance de MLModel ou None si échec
        """
        model_path_obj = Path(model_path)
        
        if not model_path_obj.exists():
            logger.error(f"Fichier modèle non trouvé: {model_path}")
            return None
        
        try:
            # Détecter le type de modèle si non fourni
            if model_type is None:
                model_type = ModelLoader._detect_model_type(model_path)
            
            # Charger le modèle selon le type
            if model_type == 'sklearn':
                model = SklearnModel(model_path_obj.stem, model_type)
            elif model_type == 'xgboost':
                model = XGBoostModel(model_path_obj.stem, model_type)
            else:
                logger.error(f"Type de modèle non supporté: {model_type}")
                return None
            
            # Charger le modèle depuis le fichier
            if model.load(model_path):
                logger.info(f"Modèle chargé avec succès: {model_path}")
                return model
            else:
                logger.error(f"Échec du chargement du modèle: {model_path}")
                return None
                
        except Exception as e:
            logger.error(f"Erreur lors du chargement du modèle {model_path}: {e}")
            return None
    
    @staticmethod
    def _detect_model_type(model_path: str) -> str:
        """
        Détecte le type de modèle depuis le fichier.
        
        Args:
            model_path: Chemin vers le fichier du modèle
        
        Returns:
            Type de modèle ('sklearn', 'xgboost', etc.)
        """
        # Essayer de charger le fichier pour détecter le type
        try:
            # Essayer pickle d'abord
            with open(model_path, 'rb') as f:
                obj = pickle.load(f)
                
                # Détecter le type depuis l'objet
                obj_type = type(obj).__module__
                
                if 'sklearn' in obj_type:
                    return 'sklearn'
                elif 'xgboost' in obj_type or 'xgb' in obj_type.lower():
                    return 'xgboost'
                else:
                    # Par défaut, considérer comme sklearn
                    return 'sklearn'
                    
        except Exception as e:
            logger.warning(f"Impossible de détecter le type de modèle: {e}")
            # Par défaut, essayer sklearn
            return 'sklearn'
    
    @staticmethod
    def load_metadata(model_path: str) -> Optional[dict]:
        """
        Charge uniquement les métadonnées d'un modèle.
        
        Args:
            model_path: Chemin vers le fichier du modèle
        
        Returns:
            Dictionnaire avec les métadonnées ou None si échec
        """
        metadata_path = Path(model_path).with_suffix('.metadata.pkl')
        
        if not metadata_path.exists():
            logger.warning(f"Fichier de métadonnées non trouvé: {metadata_path}")
            return None
        
        try:
            with open(metadata_path, 'rb') as f:
                metadata = pickle.load(f)
            return metadata
        except Exception as e:
            logger.error(f"Erreur lors du chargement des métadonnées: {e}")
            return None

