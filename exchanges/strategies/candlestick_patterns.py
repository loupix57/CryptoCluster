"""
Détection de patterns de chandelles (candlestick patterns)
Patterns supportés: Doji, Hammer, Engulfing, Shooting Star, etc.
"""

import pandas as pd
import numpy as np
from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class Candlestick:
    """Représente une chandelle avec ses caractéristiques."""
    open: float
    high: float
    low: float
    close: float
    volume: float = 0.0
    
    @property
    def body(self) -> float:
        """Taille du corps (open - close)."""
        return abs(self.close - self.open)
    
    @property
    def upper_shadow(self) -> float:
        """Ombre supérieure."""
        return self.high - max(self.open, self.close)
    
    @property
    def lower_shadow(self) -> float:
        """Ombre inférieure."""
        return min(self.open, self.close) - self.low
    
    @property
    def range(self) -> float:
        """Range total de la chandelle."""
        return self.high - self.low
    
    @property
    def is_bullish(self) -> bool:
        """True si la chandelle est haussière (close > open)."""
        return self.close > self.open
    
    @property
    def is_bearish(self) -> bool:
        """True si la chandelle est baissière (close < open)."""
        return self.close < self.open
    
    @property
    def body_percent(self) -> float:
        """Pourcentage du corps par rapport au range."""
        if self.range == 0:
            return 0.0
        return (self.body / self.range) * 100


class CandlestickPatternDetector:
    """Détecte les patterns de chandelles."""
    
    @staticmethod
    def detect_doji(candle: Candlestick, threshold: float = 0.1) -> bool:
        """
        Détecte un Doji (indécision).
        
        Un Doji a un corps très petit par rapport au range.
        """
        if candle.range == 0:
            return False
        return candle.body_percent < threshold
    
    @staticmethod
    def detect_hammer(candle: Candlestick, shadow_ratio: float = 2.0) -> bool:
        """
        Détecte un Hammer (marteau) - signal haussier.
        
        Caractéristiques:
        - Petite ombre supérieure
        - Grande ombre inférieure (au moins 2x le corps)
        - Corps dans la moitié supérieure
        """
        if candle.body == 0 or candle.range == 0:
            return False
        
        has_long_lower_shadow = candle.lower_shadow >= shadow_ratio * candle.body
        has_small_upper_shadow = candle.upper_shadow <= candle.body * 0.3
        body_in_upper_half = candle.close > (candle.low + candle.range * 0.5)
        
        return has_long_lower_shadow and has_small_upper_shadow and body_in_upper_half
    
    @staticmethod
    def detect_shooting_star(candle: Candlestick, shadow_ratio: float = 2.0) -> bool:
        """
        Détecte un Shooting Star (étoile filante) - signal baissier.
        
        Caractéristiques:
        - Petite ombre inférieure
        - Grande ombre supérieure (au moins 2x le corps)
        - Corps dans la moitié inférieure
        """
        if candle.body == 0 or candle.range == 0:
            return False
        
        has_long_upper_shadow = candle.upper_shadow >= shadow_ratio * candle.body
        has_small_lower_shadow = candle.lower_shadow <= candle.body * 0.3
        body_in_lower_half = candle.close < (candle.high - candle.range * 0.5)
        
        return has_long_upper_shadow and has_small_lower_shadow and body_in_lower_half
    
    @staticmethod
    def detect_engulfing(prev_candle: Candlestick, curr_candle: Candlestick) -> Optional[str]:
        """
        Détecte un pattern Engulfing (engloutissement).
        
        Returns:
            'bullish_engulfing' ou 'bearish_engulfing' ou None
        """
        # Bullish Engulfing: chandelle baissière suivie d'une haussière qui englobe la précédente
        if prev_candle.is_bearish and curr_candle.is_bullish:
            if curr_candle.open < prev_candle.close and curr_candle.close > prev_candle.open:
                return 'bullish_engulfing'
        
        # Bearish Engulfing: chandelle haussière suivie d'une baissière qui englobe la précédente
        if prev_candle.is_bullish and curr_candle.is_bearish:
            if curr_candle.open > prev_candle.close and curr_candle.close < prev_candle.open:
                return 'bearish_engulfing'
        
        return None
    
    @staticmethod
    def detect_three_white_soldiers(candles: list) -> bool:
        """
        Détecte Three White Soldiers (trois soldats blancs) - signal haussier.
        
        Trois chandelles haussières consécutives avec des closes progressifs.
        """
        if len(candles) < 3:
            return False
        
        for i in range(3):
            if not candles[i].is_bullish:
                return False
            if i > 0 and candles[i].close <= candles[i-1].close:
                return False
        
        return True
    
    @staticmethod
    def detect_three_black_crows(candles: list) -> bool:
        """
        Détecte Three Black Crows (trois corbeaux noirs) - signal baissier.
        
        Trois chandelles baissières consécutives avec des closes progressifs.
        """
        if len(candles) < 3:
            return False
        
        for i in range(3):
            if not candles[i].is_bearish:
                return False
            if i > 0 and candles[i].close >= candles[i-1].close:
                return False
        
        return True
    
    @staticmethod
    def detect_marubozu(candle: Candlestick, shadow_threshold: float = 0.05) -> Optional[str]:
        """
        Détecte un Marubozu (chandelle sans ombres).
        
        Returns:
            'bullish_marubozu' ou 'bearish_marubozu' ou None
        """
        if candle.range == 0:
            return None
        
        upper_shadow_percent = (candle.upper_shadow / candle.range) * 100
        lower_shadow_percent = (candle.lower_shadow / candle.range) * 100
        
        has_no_shadows = upper_shadow_percent < shadow_threshold and lower_shadow_percent < shadow_threshold
        
        if has_no_shadows:
            if candle.is_bullish:
                return 'bullish_marubozu'
            else:
                return 'bearish_marubozu'
        
        return None
    
    @staticmethod
    def detect_spinning_top(candle: Candlestick) -> bool:
        """
        Détecte un Spinning Top (toupie) - indécision.
        
        Caractéristiques:
        - Petit corps
        - Grandes ombres des deux côtés
        """
        if candle.range == 0:
            return False
        
        body_percent = candle.body_percent
        upper_shadow_percent = (candle.upper_shadow / candle.range) * 100
        lower_shadow_percent = (candle.lower_shadow / candle.range) * 100
        
        return (body_percent < 30 and 
                upper_shadow_percent > 30 and 
                lower_shadow_percent > 30)
    
    @staticmethod
    def detect_hanging_man(candle: Candlestick, prev_candle: Candlestick) -> bool:
        """
        Détecte un Hanging Man (pendu) - signal baissier après une tendance haussière.
        
        Similaire au Hammer mais apparaît après une hausse.
        """
        if not prev_candle.is_bullish:
            return False
        
        # Vérifier que c'est un pattern similaire au hammer
        if candle.body == 0 or candle.range == 0:
            return False
        
        has_long_lower_shadow = candle.lower_shadow >= 2.0 * candle.body
        has_small_upper_shadow = candle.upper_shadow <= candle.body * 0.3
        body_small = candle.body_percent < 30
        
        return has_long_lower_shadow and has_small_upper_shadow and body_small
    
    @staticmethod
    def detect_inverted_hammer(candle: Candlestick) -> bool:
        """
        Détecte un Inverted Hammer (marteau inversé) - signal haussier potentiel.
        
        Caractéristiques:
        - Grande ombre supérieure
        - Petite ombre inférieure
        - Petit corps
        """
        if candle.body == 0 or candle.range == 0:
            return False
        
        has_long_upper_shadow = candle.upper_shadow >= 2.0 * candle.body
        has_small_lower_shadow = candle.lower_shadow <= candle.body * 0.3
        body_small = candle.body_percent < 30
        
        return has_long_upper_shadow and has_small_lower_shadow and body_small
    
    @staticmethod
    def detect_all_patterns(df: pd.DataFrame) -> pd.DataFrame:
        """
        Détecte tous les patterns dans un DataFrame de chandelles.
        
        Args:
            df: DataFrame avec colonnes 'open', 'high', 'low', 'close', 'volume'
        
        Returns:
            DataFrame avec colonnes supplémentaires pour chaque pattern détecté
        """
        detector = CandlestickPatternDetector()
        patterns_df = df.copy()
        
        # Convertir en liste de Candlestick
        candles = [
            Candlestick(
                open=row['open'],
                high=row['high'],
                low=row['low'],
                close=row['close'],
                volume=row.get('volume', 0.0)
            )
            for _, row in df.iterrows()
        ]
        
        # Initialiser les colonnes de patterns
        pattern_columns = [
            'doji', 'hammer', 'shooting_star', 'bullish_engulfing', 'bearish_engulfing',
            'three_white_soldiers', 'three_black_crows', 'bullish_marubozu', 'bearish_marubozu',
            'spinning_top', 'hanging_man', 'inverted_hammer'
        ]
        
        for col in pattern_columns:
            patterns_df[col] = False
        
        # Détecter les patterns
        for i in range(len(candles)):
            candle = candles[i]
            
            # Patterns à une chandelle
            if detector.detect_doji(candle):
                patterns_df.iloc[i, patterns_df.columns.get_loc('doji')] = True
            
            if detector.detect_hammer(candle):
                patterns_df.iloc[i, patterns_df.columns.get_loc('hammer')] = True
            
            if detector.detect_shooting_star(candle):
                patterns_df.iloc[i, patterns_df.columns.get_loc('shooting_star')] = True
            
            marubozu = detector.detect_marubozu(candle)
            if marubozu == 'bullish_marubozu':
                patterns_df.iloc[i, patterns_df.columns.get_loc('bullish_marubozu')] = True
            elif marubozu == 'bearish_marubozu':
                patterns_df.iloc[i, patterns_df.columns.get_loc('bearish_marubozu')] = True
            
            if detector.detect_spinning_top(candle):
                patterns_df.iloc[i, patterns_df.columns.get_loc('spinning_top')] = True
            
            if detector.detect_inverted_hammer(candle):
                patterns_df.iloc[i, patterns_df.columns.get_loc('inverted_hammer')] = True
            
            # Patterns à deux chandelles
            if i > 0:
                prev_candle = candles[i-1]
                
                engulfing = detector.detect_engulfing(prev_candle, candle)
                if engulfing == 'bullish_engulfing':
                    patterns_df.iloc[i, patterns_df.columns.get_loc('bullish_engulfing')] = True
                elif engulfing == 'bearish_engulfing':
                    patterns_df.iloc[i, patterns_df.columns.get_loc('bearish_engulfing')] = True
                
                if detector.detect_hanging_man(candle, prev_candle):
                    patterns_df.iloc[i, patterns_df.columns.get_loc('hanging_man')] = True
            
            # Patterns à trois chandelles
            if i >= 2:
                three_candles = candles[i-2:i+1]
                
                if detector.detect_three_white_soldiers(three_candles):
                    patterns_df.iloc[i, patterns_df.columns.get_loc('three_white_soldiers')] = True
                
                if detector.detect_three_black_crows(three_candles):
                    patterns_df.iloc[i, patterns_df.columns.get_loc('three_black_crows')] = True
        
        return patterns_df

