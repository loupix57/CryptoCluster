"""
Extracteur de features depuis les données OHLCV
"""

import pandas as pd
import numpy as np
from typing import List, Dict, Any
import logging

logger = logging.getLogger(__name__)


def calculate_rsi(prices: pd.Series, period: int = 14) -> pd.Series:
    """
    Calcule le RSI (Relative Strength Index).
    
    Args:
        prices: Série de prix
        period: Période pour le calcul (défaut: 14)
    
    Returns:
        Série avec les valeurs RSI
    """
    delta = prices.diff()
    gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
    loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()
    rs = gain / loss.replace(0, np.nan)
    rsi = 100 - (100 / (1 + rs))
    return rsi.fillna(50)  # Remplacer NaN par 50 (neutre)


def calculate_macd(prices: pd.Series, fast: int = 12, slow: int = 26, signal: int = 9) -> tuple:
    """
    Calcule le MACD.
    
    Args:
        prices: Série de prix
        fast: Période EMA rapide (défaut: 12)
        slow: Période EMA lente (défaut: 26)
        signal: Période signal (défaut: 9)
    
    Returns:
        Tuple (macd, signal_line, histogram)
    """
    ema_fast = prices.ewm(span=fast).mean()
    ema_slow = prices.ewm(span=slow).mean()
    macd = ema_fast - ema_slow
    signal_line = macd.ewm(span=signal).mean()
    histogram = macd - signal_line
    return macd, signal_line, histogram


def calculate_bollinger_bands(prices: pd.Series, period: int = 20, std_dev: int = 2) -> tuple:
    """
    Calcule les Bandes de Bollinger.
    
    Args:
        prices: Série de prix
        period: Période pour la moyenne mobile (défaut: 20)
        std_dev: Nombre d'écarts-types (défaut: 2)
    
    Returns:
        Tuple (upper_band, lower_band)
    """
    sma = prices.rolling(window=period).mean()
    std = prices.rolling(window=period).std()
    upper = sma + (std * std_dev)
    lower = sma - (std * std_dev)
    return upper, lower


class FeatureExtractor:
    """
    Extracteur de features depuis les données OHLCV.
    """
    
    @staticmethod
    def extract_from_ohlcv(ohlcv_data: List[List[float]]) -> pd.DataFrame:
        """
        Extrait les features depuis des données OHLCV.
        
        Args:
            ohlcv_data: Liste de bougies [[timestamp, open, high, low, close, volume], ...]
        
        Returns:
            DataFrame avec les features
        """
        # Convertir en DataFrame
        df = pd.DataFrame(ohlcv_data, columns=['timestamp', 'open', 'high', 'low', 'close', 'volume'])
        df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
        df = df.set_index('timestamp')
        
        # Features de base
        features = pd.DataFrame()
        features['open'] = df['open']
        features['high'] = df['high']
        features['low'] = df['low']
        features['close'] = df['close']
        features['volume'] = df['volume']
        
        # Features calculées
        features['body_size'] = abs(df['close'] - df['open'])
        features['upper_shadow'] = df['high'] - df[['open', 'close']].max(axis=1)
        features['lower_shadow'] = df[['open', 'close']].min(axis=1) - df['low']
        features['total_range'] = df['high'] - df['low']
        
        # Ratios
        features['body_ratio'] = features['body_size'] / features['total_range'].replace(0, np.nan)
        features['upper_shadow_ratio'] = features['upper_shadow'] / features['total_range'].replace(0, np.nan)
        features['lower_shadow_ratio'] = features['lower_shadow'] / features['total_range'].replace(0, np.nan)
        
        # Indicateurs techniques
        features['rsi'] = calculate_rsi(df['close'], period=14)
        features['sma_20'] = df['close'].rolling(20).mean()
        features['sma_50'] = df['close'].rolling(50).mean()
        
        # MACD
        macd, signal, histogram = calculate_macd(df['close'])
        features['macd'] = macd
        features['macd_signal'] = signal
        features['macd_histogram'] = histogram
        
        # Bollinger Bands
        bb_upper, bb_lower = calculate_bollinger_bands(df['close'])
        features['bb_upper'] = bb_upper
        features['bb_lower'] = bb_lower
        features['bb_middle'] = (bb_upper + bb_lower) / 2
        
        # Features de momentum
        features['price_change'] = df['close'].diff()
        features['price_change_pct'] = df['close'].pct_change()
        features['volume_change'] = df['volume'].diff()
        
        return features
    
    @staticmethod
    def extract_from_dict(data: Dict[str, Any]) -> List[float]:
        """
        Extrait les features depuis un dictionnaire (format utilisé par les pipelines d'inference).
        
        Args:
            data: Dictionnaire avec 'ohlcv' et 'indicators'
        
        Returns:
            Liste de features (valeurs numériques)
        """
        features = []
        
        # OHLCV
        ohlcv = data.get('ohlcv', [])
        if len(ohlcv) >= 4:
            features.extend(ohlcv[:4])  # open, high, low, close
        else:
            features.extend([0.0] * 4)
        
        # Volume
        if len(ohlcv) >= 5:
            features.append(ohlcv[4])
        else:
            features.append(0.0)
        
        # Indicateurs
        indicators = data.get('indicators', {})
        
        # RSI
        features.append(float(indicators.get('rsi', 50.0)))
        
        # MACD
        if 'macd' in indicators:
            macd = indicators['macd']
            if isinstance(macd, (list, tuple)) and len(macd) >= 3:
                features.extend([float(macd[0]), float(macd[1]), float(macd[2])])
            else:
                features.extend([0.0, 0.0, 0.0])
        else:
            features.extend([0.0, 0.0, 0.0])
        
        # SMA
        features.append(float(indicators.get('sma_20', 0.0)))
        features.append(float(indicators.get('sma_50', 0.0)))
        
        # Bollinger Bands
        features.append(float(indicators.get('bb_upper', 0.0)))
        features.append(float(indicators.get('bb_lower', 0.0)))
        
        return features

