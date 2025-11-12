"""
Pipeline d'inference pour prédiction de prix
"""

import logging
from typing import Any, Dict, List
from .base_inference import BaseInference
from ..base_model import MLModel

logger = logging.getLogger(__name__)


class PriceInference(BaseInference):
    """
    Pipeline d'inference pour prédiction de prix de cryptomonnaies.
    
    Prend en entrée des données OHLCV et des indicateurs techniques,
    et retourne une prédiction de prix.
    """
    
    def __init__(self, model: MLModel):
        """
        Initialise le pipeline d'inference pour prix.
        
        Args:
            model: Modèle ML pour prédiction de prix
        """
        super().__init__(model)
    
    def _prepare_features(self, raw_data: Any) -> List[float]:
        """
        Prépare les features depuis les données OHLCV et indicateurs.
        
        Args:
            raw_data: Dictionnaire avec 'ohlcv' et 'indicators'
                - ohlcv: Liste [open, high, low, close, volume]
                - indicators: Dictionnaire avec indicateurs techniques
        
        Returns:
            Liste de features
        """
        features = []
        
        # Extraire les données OHLCV
        if isinstance(raw_data, dict):
            ohlcv = raw_data.get('ohlcv', [])
            indicators = raw_data.get('indicators', {})
            
            # Ajouter OHLCV
            if len(ohlcv) >= 4:
                features.extend(ohlcv[:4])  # open, high, low, close
            else:
                # Remplir avec des zéros si manquant
                features.extend([0.0] * (4 - len(ohlcv)))
            
            # Ajouter le volume si disponible
            if len(ohlcv) >= 5:
                features.append(ohlcv[4])  # volume
            else:
                features.append(0.0)
            
            # Ajouter les indicateurs techniques
            # RSI
            if 'rsi' in indicators:
                features.append(float(indicators['rsi']))
            else:
                features.append(50.0)  # Valeur neutre
            
            # MACD
            if 'macd' in indicators:
                macd = indicators['macd']
                if isinstance(macd, (list, tuple)) and len(macd) >= 3:
                    features.extend([float(macd[0]), float(macd[1]), float(macd[2])])
                else:
                    features.extend([0.0, 0.0, 0.0])
            else:
                features.extend([0.0, 0.0, 0.0])
            
            # Moyennes mobiles
            if 'sma_20' in indicators:
                features.append(float(indicators['sma_20']))
            else:
                features.append(0.0)
            
            if 'sma_50' in indicators:
                features.append(float(indicators['sma_50']))
            else:
                features.append(0.0)
            
            # Bollinger Bands
            if 'bb_upper' in indicators:
                features.append(float(indicators['bb_upper']))
            else:
                features.append(0.0)
            
            if 'bb_lower' in indicators:
                features.append(float(indicators['bb_lower']))
            else:
                features.append(0.0)
        
        else:
            # Si raw_data n'est pas un dict, essayer de le convertir
            logger.warning(f"Format de données inattendu: {type(raw_data)}")
            # Retourner des features par défaut
            features = [0.0] * 15  # 15 features par défaut
        
        return features
    
    def _format_result(self, prediction: float, raw_data: Any) -> Dict[str, Any]:
        """
        Formate les résultats de la prédiction de prix.
        
        Args:
            prediction: Prédiction de prix
            raw_data: Données brutes originales
        
        Returns:
            Dictionnaire avec les résultats formatés
        """
        result = super()._format_result(prediction, raw_data)
        
        # Ajouter des informations supplémentaires
        if isinstance(raw_data, dict):
            current_price = None
            if 'ohlcv' in raw_data and len(raw_data['ohlcv']) >= 4:
                current_price = raw_data['ohlcv'][3]  # close
            
            if current_price is not None:
                price_change = prediction - current_price
                price_change_pct = (price_change / current_price) * 100 if current_price > 0 else 0
                
                result.update({
                    'current_price': current_price,
                    'predicted_price': prediction,
                    'price_change': price_change,
                    'price_change_pct': price_change_pct
                })
        
        return result

