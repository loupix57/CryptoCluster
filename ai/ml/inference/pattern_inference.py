"""
Pipeline d'inference pour classification de patterns de chandelles
"""

import logging
from typing import Any, Dict, List
from .base_inference import BaseInference
from ..base_model import MLModel

logger = logging.getLogger(__name__)


class PatternInference(BaseInference):
    """
    Pipeline d'inference pour classification de patterns de chandelles.
    
    Prend en entrée des données OHLCV et retourne une classification
    du pattern (ex: 'bullish', 'bearish', 'neutral').
    """
    
    def __init__(self, model: MLModel):
        """
        Initialise le pipeline d'inference pour patterns.
        
        Args:
            model: Modèle ML pour classification de patterns
        """
        super().__init__(model)
        self.pattern_classes = ['bullish', 'bearish', 'neutral']  # Par défaut
    
    def _prepare_features(self, raw_data: Any) -> List[float]:
        """
        Prépare les features depuis les données OHLCV.
        
        Args:
            raw_data: Dictionnaire avec 'ohlcv' ou liste de bougies
                - ohlcv: Liste [open, high, low, close, volume] ou liste de bougies
        
        Returns:
            Liste de features
        """
        features = []
        
        # Extraire les données OHLCV
        if isinstance(raw_data, dict):
            ohlcv = raw_data.get('ohlcv', [])
        elif isinstance(raw_data, list):
            # Si c'est une liste de bougies, prendre la dernière
            if raw_data and isinstance(raw_data[0], list):
                ohlcv = raw_data[-1] if len(raw_data[-1]) >= 4 else []
            else:
                ohlcv = raw_data
        else:
            ohlcv = []
        
        # Ajouter OHLCV
        if len(ohlcv) >= 4:
            open_price = float(ohlcv[0])
            high_price = float(ohlcv[1])
            low_price = float(ohlcv[2])
            close_price = float(ohlcv[3])
            
            # Features de base
            features.extend([open_price, high_price, low_price, close_price])
            
            # Features calculées
            body_size = abs(close_price - open_price)
            upper_shadow = high_price - max(open_price, close_price)
            lower_shadow = min(open_price, close_price) - low_price
            total_range = high_price - low_price
            
            features.extend([body_size, upper_shadow, lower_shadow, total_range])
            
            # Ratios
            if total_range > 0:
                body_ratio = body_size / total_range
                upper_shadow_ratio = upper_shadow / total_range
                lower_shadow_ratio = lower_shadow / total_range
            else:
                body_ratio = 0.0
                upper_shadow_ratio = 0.0
                lower_shadow_ratio = 0.0
            
            features.extend([body_ratio, upper_shadow_ratio, lower_shadow_ratio])
            
            # Direction (1 pour bullish, -1 pour bearish)
            direction = 1.0 if close_price > open_price else -1.0
            features.append(direction)
            
            # Volume si disponible
            if len(ohlcv) >= 5:
                features.append(float(ohlcv[4]))
            else:
                features.append(0.0)
        else:
            # Remplir avec des zéros si manquant
            features = [0.0] * 13  # 13 features par défaut
        
        return features
    
    def _post_process(self, prediction: float, raw_data: Any) -> str:
        """
        Post-traite la prédiction pour retourner un nom de pattern.
        
        Args:
            prediction: Prédiction brute (probabilité ou classe)
            raw_data: Données brutes originales
        
        Returns:
            Nom du pattern ('bullish', 'bearish', 'neutral')
        """
        # Si c'est une probabilité, convertir en classe
        if isinstance(prediction, float):
            if prediction > 0.6:
                return 'bullish'
            elif prediction < 0.4:
                return 'bearish'
            else:
                return 'neutral'
        else:
            # Si c'est déjà une classe, retourner telle quelle
            return str(prediction)
    
    def _format_result(self, prediction: str, raw_data: Any) -> Dict[str, Any]:
        """
        Formate les résultats de la classification de pattern.
        
        Args:
            prediction: Nom du pattern
            raw_data: Données brutes originales
        
        Returns:
            Dictionnaire avec les résultats formatés
        """
        result = super()._format_result(prediction, raw_data)
        
        # Ajouter des informations supplémentaires
        result.update({
            'pattern': prediction,
            'pattern_type': prediction  # Alias pour compatibilité
        })
        
        return result

