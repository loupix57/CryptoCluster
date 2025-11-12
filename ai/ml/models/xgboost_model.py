"""
Modèle XGBoost (léger pour Raspberry Pi)
"""

import logging
import pickle
import joblib
from pathlib import Path
from typing import List, Optional
from ..base_model import MLModel

logger = logging.getLogger(__name__)


class XGBoostModel(MLModel):
    """
    Implémentation concrète utilisant XGBoost.
    
    Modèles légers adaptés aux Raspberry Pi 3B+ :
    - Modèles avec peu d'arbres (< 100)
    - Profondeur limitée (< 5)
    - Modèles pré-entraînés et optimisés
    """
    
    def __init__(self, model_name: str, model_type: str = 'xgboost'):
        """
        Initialise un modèle XGBoost.
        
        Args:
            model_name: Nom du modèle
            model_type: Type de modèle ('xgboost')
        """
        super().__init__(model_name, model_type)
        self.model = None
        self.feature_names: Optional[List[str]] = None
    
    def load(self, model_path: str) -> bool:
        """
        Charge un modèle XGBoost pré-entraîné.
        
        Args:
            model_path: Chemin vers le fichier du modèle (.pkl ou .joblib)
        
        Returns:
            True si le chargement réussit, False sinon
        """
        try:
            model_path_obj = Path(model_path)
            
            # Essayer joblib d'abord
            if model_path.endswith('.joblib') or model_path.endswith('.pkl'):
                try:
                    self.model = joblib.load(model_path)
                except:
                    # Essayer pickle si joblib échoue
                    with open(model_path, 'rb') as f:
                        self.model = pickle.load(f)
            else:
                # Essayer les deux formats
                try:
                    self.model = joblib.load(model_path)
                except:
                    with open(model_path, 'rb') as f:
                        self.model = pickle.load(f)
            
            # Charger les métadonnées si disponibles
            metadata_path = model_path_obj.with_suffix('.metadata.pkl')
            if metadata_path.exists():
                try:
                    with open(metadata_path, 'rb') as f:
                        self.metadata = pickle.load(f)
                    self.feature_names = self.metadata.get('feature_names')
                except Exception as e:
                    logger.warning(f"Impossible de charger les métadonnées: {e}")
            
            self.is_loaded = True
            logger.info(f"Modèle XGBoost chargé: {model_path}")
            return True
            
        except Exception as e:
            logger.error(f"Erreur lors du chargement du modèle XGBoost {model_path}: {e}")
            self.is_loaded = False
            return False
    
    def predict(self, features: List[float]) -> float:
        """
        Fait une prédiction avec le modèle XGBoost.
        
        Args:
            features: Liste de features (valeurs numériques)
        
        Returns:
            Prédiction (valeur numérique)
        """
        if not self.is_loaded or self.model is None:
            raise RuntimeError(f"Modèle {self.model_name} n'est pas chargé")
        
        try:
            import numpy as np
            import xgboost as xgb
            
            # Convertir en format attendu par XGBoost
            features_array = np.array(features).reshape(1, -1)
            
            # Faire la prédiction
            prediction = self.model.predict(features_array)[0]
            
            # Si c'est un array, extraire la valeur
            if hasattr(prediction, 'item'):
                prediction = prediction.item()
            
            return float(prediction)
            
        except ImportError:
            logger.error("XGBoost n'est pas installé. Installez-le avec: pip install xgboost")
            raise
        except Exception as e:
            logger.error(f"Erreur lors de la prédiction avec {self.model_name}: {e}")
            raise
    
    def predict_batch(self, features_list: List[List[float]]) -> List[float]:
        """
        Fait plusieurs prédictions en batch.
        
        Args:
            features_list: Liste de listes de features
        
        Returns:
            Liste de prédictions
        """
        if not self.is_loaded or self.model is None:
            raise RuntimeError(f"Modèle {self.model_name} n'est pas chargé")
        
        try:
            import numpy as np
            features_array = np.array(features_list)
            
            # Faire les prédictions en batch
            predictions = self.model.predict(features_array)
            
            # Convertir en liste de floats
            if hasattr(predictions, 'tolist'):
                return [float(p) for p in predictions.tolist()]
            else:
                return [float(p) for p in predictions]
                
        except Exception as e:
            logger.error(f"Erreur lors de la prédiction batch avec {self.model_name}: {e}")
            raise

