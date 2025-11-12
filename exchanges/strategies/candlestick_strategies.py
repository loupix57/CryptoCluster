"""
Stratégies basées sur les patterns de chandelles
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Optional, Tuple
from .base_strategy import BaseStrategy, Signal, Trade
from .candlestick_patterns import CandlestickPatternDetector, Candlestick


class EngulfingStrategy(BaseStrategy):
    """Stratégie basée sur les patterns Engulfing."""
    
    def __init__(self, params: Dict = None):
        super().__init__('EngulfingStrategy', params)
        self.detector = CandlestickPatternDetector()
        self.min_periods = 2
    
    def generate_signal(self, df: pd.DataFrame, current_index: int) -> Optional[Signal]:
        if current_index < 1:
            return None
        
        if not self.validate_data(df.iloc[:current_index+1], min_periods=2):
            return None
        
        prev_row = df.iloc[current_index - 1]
        curr_row = df.iloc[current_index]
        
        prev_candle = Candlestick(
            open=prev_row['open'],
            high=prev_row['high'],
            low=prev_row['low'],
            close=prev_row['close']
        )
        
        curr_candle = Candlestick(
            open=curr_row['open'],
            high=curr_row['high'],
            low=curr_row['low'],
            close=curr_row['close']
        )
        
        engulfing = self.detector.detect_engulfing(prev_candle, curr_candle)
        
        if engulfing == 'bullish_engulfing':
            return Signal(
                symbol=df.iloc[current_index].get('symbol', 'UNKNOWN'),
                exchange_id=df.iloc[current_index].get('exchange_id', 'UNKNOWN'),
                signal_type='BUY',
                strength=0.7,
                price=curr_row['close'],
                timestamp=df.index[current_index],
                reason='Bullish Engulfing Pattern',
                metadata={'pattern': 'bullish_engulfing'}
            )
        elif engulfing == 'bearish_engulfing':
            return Signal(
                symbol=df.iloc[current_index].get('symbol', 'UNKNOWN'),
                exchange_id=df.iloc[current_index].get('exchange_id', 'UNKNOWN'),
                signal_type='SELL',
                strength=0.7,
                price=curr_row['close'],
                timestamp=df.index[current_index],
                reason='Bearish Engulfing Pattern',
                metadata={'pattern': 'bearish_engulfing'}
            )
        
        return None
    
    def backtest(self, df: pd.DataFrame, initial_capital: float = 10000.0) -> Tuple[List[Trade], pd.Series]:
        capital = initial_capital
        position = None
        trades = []
        equity_curve = [initial_capital]
        
        for i in range(1, len(df)):
            signal = self.generate_signal(df, i)
            price = df['close'].iloc[i]
            
            if signal and signal.signal_type == 'BUY' and position is None:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
                entry_capital = capital
            
            elif signal and signal.signal_type == 'SELL' and position == 'LONG':
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * entry_capital
                capital += pnl
                
                trades.append(Trade(
                    entry_time=entry_time,
                    exit_time=exit_time,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    amount=entry_capital / entry_price,
                    pnl=pnl,
                    pnl_percent=(pnl / entry_capital) * 100
                ))
                
                position = None
            
            equity_curve.append(capital)
        
        return trades, pd.Series(equity_curve, index=df.index[:len(equity_curve)])


class HammerShootingStarStrategy(BaseStrategy):
    """Stratégie basée sur Hammer et Shooting Star."""
    
    def __init__(self, params: Dict = None):
        super().__init__('HammerShootingStarStrategy', params)
        self.detector = CandlestickPatternDetector()
        self.min_periods = 1
    
    def generate_signal(self, df: pd.DataFrame, current_index: int) -> Optional[Signal]:
        if not self.validate_data(df.iloc[:current_index+1], min_periods=1):
            return None
        
        row = df.iloc[current_index]
        candle = Candlestick(
            open=row['open'],
            high=row['high'],
            low=row['low'],
            close=row['close']
        )
        
        if self.detector.detect_hammer(candle):
            return Signal(
                symbol=row.get('symbol', 'UNKNOWN'),
                exchange_id=row.get('exchange_id', 'UNKNOWN'),
                signal_type='BUY',
                strength=0.6,
                price=row['close'],
                timestamp=df.index[current_index],
                reason='Hammer Pattern',
                metadata={'pattern': 'hammer'}
            )
        
        if self.detector.detect_shooting_star(candle):
            return Signal(
                symbol=row.get('symbol', 'UNKNOWN'),
                exchange_id=row.get('exchange_id', 'UNKNOWN'),
                signal_type='SELL',
                strength=0.6,
                price=row['close'],
                timestamp=df.index[current_index],
                reason='Shooting Star Pattern',
                metadata={'pattern': 'shooting_star'}
            )
        
        return None
    
    def backtest(self, df: pd.DataFrame, initial_capital: float = 10000.0) -> Tuple[List[Trade], pd.Series]:
        capital = initial_capital
        position = None
        trades = []
        equity_curve = [initial_capital]
        
        for i in range(len(df)):
            signal = self.generate_signal(df, i)
            price = df['close'].iloc[i]
            
            if signal and signal.signal_type == 'BUY' and position is None:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
                entry_capital = capital
            
            elif signal and signal.signal_type == 'SELL' and position == 'LONG':
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * entry_capital
                capital += pnl
                
                trades.append(Trade(
                    entry_time=entry_time,
                    exit_time=exit_time,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    amount=entry_capital / entry_price,
                    pnl=pnl,
                    pnl_percent=(pnl / entry_capital) * 100
                ))
                
                position = None
            
            equity_curve.append(capital)
        
        return trades, pd.Series(equity_curve, index=df.index[:len(equity_curve)])


class ThreeSoldiersCrowsStrategy(BaseStrategy):
    """Stratégie basée sur Three White Soldiers et Three Black Crows."""
    
    def __init__(self, params: Dict = None):
        super().__init__('ThreeSoldiersCrowsStrategy', params)
        self.detector = CandlestickPatternDetector()
        self.min_periods = 3
    
    def generate_signal(self, df: pd.DataFrame, current_index: int) -> Optional[Signal]:
        if current_index < 2:
            return None
        
        if not self.validate_data(df.iloc[:current_index+1], min_periods=3):
            return None
        
        candles = [
            Candlestick(
                open=df.iloc[current_index - 2]['open'],
                high=df.iloc[current_index - 2]['high'],
                low=df.iloc[current_index - 2]['low'],
                close=df.iloc[current_index - 2]['close']
            ),
            Candlestick(
                open=df.iloc[current_index - 1]['open'],
                high=df.iloc[current_index - 1]['high'],
                low=df.iloc[current_index - 1]['low'],
                close=df.iloc[current_index - 1]['close']
            ),
            Candlestick(
                open=df.iloc[current_index]['open'],
                high=df.iloc[current_index]['high'],
                low=df.iloc[current_index]['low'],
                close=df.iloc[current_index]['close']
            )
        ]
        
        if self.detector.detect_three_white_soldiers(candles):
            return Signal(
                symbol=df.iloc[current_index].get('symbol', 'UNKNOWN'),
                exchange_id=df.iloc[current_index].get('exchange_id', 'UNKNOWN'),
                signal_type='BUY',
                strength=0.8,
                price=df.iloc[current_index]['close'],
                timestamp=df.index[current_index],
                reason='Three White Soldiers Pattern',
                metadata={'pattern': 'three_white_soldiers'}
            )
        
        if self.detector.detect_three_black_crows(candles):
            return Signal(
                symbol=df.iloc[current_index].get('symbol', 'UNKNOWN'),
                exchange_id=df.iloc[current_index].get('exchange_id', 'UNKNOWN'),
                signal_type='SELL',
                strength=0.8,
                price=df.iloc[current_index]['close'],
                timestamp=df.index[current_index],
                reason='Three Black Crows Pattern',
                metadata={'pattern': 'three_black_crows'}
            )
        
        return None
    
    def backtest(self, df: pd.DataFrame, initial_capital: float = 10000.0) -> Tuple[List[Trade], pd.Series]:
        capital = initial_capital
        position = None
        trades = []
        equity_curve = [initial_capital]
        
        for i in range(2, len(df)):
            signal = self.generate_signal(df, i)
            price = df['close'].iloc[i]
            
            if signal and signal.signal_type == 'BUY' and position is None:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
                entry_capital = capital
            
            elif signal and signal.signal_type == 'SELL' and position == 'LONG':
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * entry_capital
                capital += pnl
                
                trades.append(Trade(
                    entry_time=entry_time,
                    exit_time=exit_time,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    amount=entry_capital / entry_price,
                    pnl=pnl,
                    pnl_percent=(pnl / entry_capital) * 100
                ))
                
                position = None
            
            equity_curve.append(capital)
        
        return trades, pd.Series(equity_curve, index=df.index[:len(equity_curve)])


class CombinedCandlestickStrategy(BaseStrategy):
    """Stratégie combinant plusieurs patterns de chandelles."""
    
    def __init__(self, params: Dict = None):
        super().__init__('CombinedCandlestickStrategy', params)
        self.detector = CandlestickPatternDetector()
        self.min_periods = 3
        
        # Patterns haussiers avec leur force
        self.bullish_patterns = {
            'bullish_engulfing': 0.7,
            'hammer': 0.6,
            'three_white_soldiers': 0.8,
            'inverted_hammer': 0.5
        }
        
        # Patterns baissiers avec leur force
        self.bearish_patterns = {
            'bearish_engulfing': 0.7,
            'shooting_star': 0.6,
            'three_black_crows': 0.8,
            'hanging_man': 0.6
        }
    
    def generate_signal(self, df: pd.DataFrame, current_index: int) -> Optional[Signal]:
        if current_index < 1:
            return None
        
        if not self.validate_data(df.iloc[:current_index+1], min_periods=2):
            return None
        
        row = df.iloc[current_index]
        candle = Candlestick(
            open=row['open'],
            high=row['high'],
            low=row['low'],
            close=row['close']
        )
        
        # Détecter les patterns haussiers
        bullish_strength = 0.0
        bullish_patterns_found = []
        
        if current_index > 0:
            prev_candle = Candlestick(
                open=df.iloc[current_index - 1]['open'],
                high=df.iloc[current_index - 1]['high'],
                low=df.iloc[current_index - 1]['low'],
                close=df.iloc[current_index - 1]['close']
            )
            
            engulfing = self.detector.detect_engulfing(prev_candle, candle)
            if engulfing == 'bullish_engulfing':
                bullish_strength += self.bullish_patterns['bullish_engulfing']
                bullish_patterns_found.append('bullish_engulfing')
        
        if self.detector.detect_hammer(candle):
            bullish_strength += self.bullish_patterns['hammer']
            bullish_patterns_found.append('hammer')
        
        if self.detector.detect_inverted_hammer(candle):
            bullish_strength += self.bullish_patterns['inverted_hammer']
            bullish_patterns_found.append('inverted_hammer')
        
        if current_index >= 2:
            three_candles = [
                Candlestick(
                    open=df.iloc[current_index - 2]['open'],
                    high=df.iloc[current_index - 2]['high'],
                    low=df.iloc[current_index - 2]['low'],
                    close=df.iloc[current_index - 2]['close']
                ),
                Candlestick(
                    open=df.iloc[current_index - 1]['open'],
                    high=df.iloc[current_index - 1]['high'],
                    low=df.iloc[current_index - 1]['low'],
                    close=df.iloc[current_index - 1]['close']
                ),
                candle
            ]
            
            if self.detector.detect_three_white_soldiers(three_candles):
                bullish_strength += self.bullish_patterns['three_white_soldiers']
                bullish_patterns_found.append('three_white_soldiers')
        
        # Détecter les patterns baissiers
        bearish_strength = 0.0
        bearish_patterns_found = []
        
        if current_index > 0:
            prev_candle = Candlestick(
                open=df.iloc[current_index - 1]['open'],
                high=df.iloc[current_index - 1]['high'],
                low=df.iloc[current_index - 1]['low'],
                close=df.iloc[current_index - 1]['close']
            )
            
            engulfing = self.detector.detect_engulfing(prev_candle, candle)
            if engulfing == 'bearish_engulfing':
                bearish_strength += self.bearish_patterns['bearish_engulfing']
                bearish_patterns_found.append('bearish_engulfing')
            
            if self.detector.detect_hanging_man(candle, prev_candle):
                bearish_strength += self.bearish_patterns['hanging_man']
                bearish_patterns_found.append('hanging_man')
        
        if self.detector.detect_shooting_star(candle):
            bearish_strength += self.bearish_patterns['shooting_star']
            bearish_patterns_found.append('shooting_star')
        
        if current_index >= 2:
            three_candles = [
                Candlestick(
                    open=df.iloc[current_index - 2]['open'],
                    high=df.iloc[current_index - 2]['high'],
                    low=df.iloc[current_index - 2]['low'],
                    close=df.iloc[current_index - 2]['close']
                ),
                Candlestick(
                    open=df.iloc[current_index - 1]['open'],
                    high=df.iloc[current_index - 1]['high'],
                    low=df.iloc[current_index - 1]['low'],
                    close=df.iloc[current_index - 1]['close']
                ),
                candle
            ]
            
            if self.detector.detect_three_black_crows(three_candles):
                bearish_strength += self.bearish_patterns['three_black_crows']
                bearish_patterns_found.append('three_black_crows')
        
        # Générer le signal le plus fort
        threshold = self.params.get('threshold', 0.5)
        
        if bullish_strength >= threshold and bullish_strength > bearish_strength:
            return Signal(
                symbol=row.get('symbol', 'UNKNOWN'),
                exchange_id=row.get('exchange_id', 'UNKNOWN'),
                signal_type='BUY',
                strength=min(bullish_strength, 1.0),
                price=row['close'],
                timestamp=df.index[current_index],
                reason=f'Combined Bullish Patterns: {", ".join(bullish_patterns_found)}',
                metadata={'patterns': bullish_patterns_found, 'strength': bullish_strength}
            )
        
        if bearish_strength >= threshold and bearish_strength > bullish_strength:
            return Signal(
                symbol=row.get('symbol', 'UNKNOWN'),
                exchange_id=row.get('exchange_id', 'UNKNOWN'),
                signal_type='SELL',
                strength=min(bearish_strength, 1.0),
                price=row['close'],
                timestamp=df.index[current_index],
                reason=f'Combined Bearish Patterns: {", ".join(bearish_patterns_found)}',
                metadata={'patterns': bearish_patterns_found, 'strength': bearish_strength}
            )
        
        return None
    
    def backtest(self, df: pd.DataFrame, initial_capital: float = 10000.0) -> Tuple[List[Trade], pd.Series]:
        capital = initial_capital
        position = None
        trades = []
        equity_curve = [initial_capital]
        
        for i in range(1, len(df)):
            signal = self.generate_signal(df, i)
            price = df['close'].iloc[i]
            
            if signal and signal.signal_type == 'BUY' and position is None:
                position = 'LONG'
                entry_price = price
                entry_time = df.index[i]
                entry_capital = capital
            
            elif signal and signal.signal_type == 'SELL' and position == 'LONG':
                exit_price = price
                exit_time = df.index[i]
                pnl = (exit_price - entry_price) / entry_price * entry_capital
                capital += pnl
                
                trades.append(Trade(
                    entry_time=entry_time,
                    exit_time=exit_time,
                    entry_price=entry_price,
                    exit_price=exit_price,
                    amount=entry_capital / entry_price,
                    pnl=pnl,
                    pnl_percent=(pnl / entry_capital) * 100
                ))
                
                position = None
            
            equity_curve.append(capital)
        
        return trades, pd.Series(equity_curve, index=df.index[:len(equity_curve)])

